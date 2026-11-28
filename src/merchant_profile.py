"""Build the demo merchant's assessment exclusively from evidence supplied for that account."""
from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import defaultdict
from dataclasses import asdict
from datetime import date, timedelta
from math import isfinite
from pathlib import Path

import pandas as pd

from views import verify
from .collateral import assess_assets
from .features import build_features
from .mixed_accounts import classify_mixed_account
from .model import score_vendors
from .obligations import verify_bills
from .policy import band_for
from .review import review_payments
from .statement_reader import read_statement

AS_OF = date(2026, 11, 25)
PACKS = Path(__file__).resolve().parents[1] / "data" / "live-demo"
STALL_TYPES = {"demo01": "food", "demo02": "repair", "demo03": "sewing"}


def _records(frame):
    """Convert pandas nullable scalars and dates to JSON types for both the UI and PDF."""
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def _holder_matches(text, names):
    """Prefer the issuer's named account field. A mention in the ledger is insufficient."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    labelled = re.compile(r"^(?:issued to|account holder|account name|registered owner|owner|ชื่อบัญชี)"
                          r"(?=[\s:\-]|$)\s*[:\-]?\s*(.*)$", re.I)
    fields = []
    for i, line in enumerate(lines):
        field = labelled.fullmatch(line)
        if field:
            fields.append(field[1] or (lines[i + 1] if i + 1 < len(lines) else ""))
        elif re.fullmatch(r"DEMO\d+\s*/\s*PERSONAL-\d+", line, re.I) and i + 1 < len(lines):
            fields.append(lines[i + 1])
    expected = {name.casefold() for name in names}
    if fields:
        return all(field.strip().casefold() in expected for field in fields)
    # Simple exported bills may put the holder alone in the document header.
    return any(line.casefold() in expected for line in lines[:10])


def _doc(filename, eid, holder, status, reason, checks=()):
    return dict(filename=filename, eid=eid, holder_match=holder, status=status,
                reason=reason, checks=[asdict(c) for c in checks])


def _business_evidence(text, *, asset=False):
    """Use explicit account class/use or ownership fields, never marketing or footer text."""
    if re.search(r"\b(?:household|residential|domestic use|personal(?: use| property)?|private(?:ly)? owned|"
                 r"non[- ]?(?:business|commercial)|not\b[^\n.;]{0,35}\b(?:business|commercial|shop))\b",
                 text, re.I):
        return False
    if asset:
        pattern = (r"(?:ownership(?: class| type)?|registered ownership|asset ownership)\s*:\s*"
                   r"(?:business|commercial|shop)[- ]owned|(?:business|commercial|shop)[- ]owned asset")
    else:
        pattern = (r"(?:account (?:class|type|use)|account classification|service (?:class|type|use)|"
                   r"tariff(?: class)?|(?:registered )?(?:premises|billing) type|usage|purpose)\s*:\s*"
                   r"(?:business|commercial|retail|shop|stall|workshop)(?: use| premises| account)?"
                   r"|(?:business|commercial) (?:electricity|water|phone|utility|rent)(?: service)? bill"
                   r"|(?:business|commercial) (?:account|tariff)|(?:market |business )?stall rent(?: bill)?")
    return any(re.fullmatch(pattern, line.strip(), re.I) for line in text.splitlines())


def _asset(proof, text, vendor_id, doc_id):
    claim = dict(vendor_id=vendor_id, asset_id=doc_id, asset_type=proof.eid,
                 ownership_claim="owned" if _business_evidence(text, asset=True) else "business_ownership_unconfirmed",
                 evidence_ref=proof.file)
    if re.search(r"\b(?:leased|rented|third.party owned)\b", text, re.I):
        claim["ownership_claim"] = "leased"
    for field, pattern in {
        "land_sqwah": r"([\d,.]+)\s*(?:sq(?:uare)?\.? wah|ตร\.ว\.|ตารางวา)",
        "weight_baht": r"([\d,.]+)\s*(?:baht[- ]weight|บาททอง)",
        "size_sqm": r"([\d,.]+)\s*(?:sq(?:uare)?\.? m(?:et(?:er|re)s?)?\b|m²)",
        "age_years": r"([\d,.]+)\s*years? old",
    }.items():
        match = re.search(pattern, text, re.I)
        if match:
            number = match[1].replace(",", "")
            preceding = text[match.start(1) - 1:match.start(1)]
            if re.fullmatch(r"\d+(?:\.\d+)?", number) and not re.match(r"[\w+\-]", preceding):
                value = float(number)
                if isfinite(value) and 0 < value <= 10**9:
                    claim[field] = value
    encumbrance = "unknown"
    if re.search(r"\b(?:no (?:active )?lien|unencumbered|free of liens)\b", text, re.I):
        encumbrance = "none"
    elif re.search(r"\b(?:pledged|lien|encumbered)\b", text, re.I):
        encumbrance = "pledged"
    proof_row = dict(vendor_id=vendor_id, asset_id=doc_id, evidence_ref=proof.file,
                     evidence_type="ownership_document" if proof.status == "verified" else "pending",
                     encumbrance_status=encumbrance)
    return claim, proof_row


def assess_profile(profile_id, documents):
    """Assess one Diya demo account as of 25 November 2026. documents maps filename to PDF bytes."""
    if profile_id not in STALL_TYPES:
        raise ValueError("Choose one of demo01, demo02 or demo03")
    vendor = profile_id.upper()
    roster = [dict(vendor_id=vendor, stall_type=STALL_TYPES[profile_id])]
    folder = PACKS / profile_id
    known = {hashlib.sha256(f.read_bytes()).digest(): f.name for f in folder.glob("*.pdf")}
    foreign_letters = {hashlib.sha256(f.read_bytes()).digest() for f in PACKS.glob("demo*/employer-letter.pdf")
                       if f.parent != folder}
    doc_rows, statements, declarations = [], [], []
    claims, asset_proofs, bills, demo_phones = [], [], {}, set()
    seen_text, issues = {}, []
    bill_sources, duplicate_sources = defaultdict(set), {}
    for filename, data in sorted(documents.items(), key=lambda item: hashlib.sha256(item[1]).digest() not in known):
        filename = Path(filename).name
        payload_id = hashlib.sha256(data).digest()
        fixture = known.get(payload_id)
        proof = verify.check_pdf(data, filename, profile_id)
        try:
            text = verify.read_text(data)
        except Exception:
            text = ""
        signature = hashlib.sha256(" ".join(text.split()).encode()).hexdigest() if text else payload_id.hex()
        if signature in seen_text:
            duplicate_sources[filename] = seen_text[signature]
            doc_rows.append(_doc(filename, proof.eid, False, "duplicate", "This document is already included"))
            continue
        seen_text[signature] = filename
        if payload_id in foreign_letters:
            doc_rows.append(_doc(filename, "employment", False, "failed", "Document holder does not match this account"))
            continue
        if fixture == "employer-letter.pdf":
            with (folder / "declared-counterparties.csv").open(encoding="utf-8-sig", newline="") as f:
                declarations.extend(row for row in csv.DictReader(f) if row["vendor_id"] == vendor)
            doc_rows.append(_doc(filename, "employment", True, "verified",
                                 "Matched the profile's employment letter. Wages are excluded from the business score."))
            continue
        holder = _holder_matches(text, verify.HOLDERS[profile_id])
        status = proof.status if holder else "failed"
        failures = [c.detail for c in proof.checks if not c.ok]
        reason = " ".join(failures) if failures else "Document checks passed"
        if proof.eid and not holder:
            reason = "Document holder does not match this account"
        doc = _doc(filename, proof.eid, holder, status, reason, proof.checks)
        if proof.eid:
            for check in doc["checks"]:
                if check["label"] == "Name matches account holder":
                    check.update(ok=holder, detail=verify.HOLDERS[profile_id][0] if holder else reason)
        doc_rows.append(doc)
        if proof.eid in verify.BILL_TYPES:
            for row in verify.bill_rows([proof], vendor):
                # Same holder, bill type, payee, and due date correspond to one obligation.
                key = (row["bill_type"], (row["payee"] or "").strip().casefold(), row["due_date"])
                bill_id = "|".join((vendor, *key))
                row.update(bill_id=bill_id, account_matches_shop=holder)
                if not holder:
                    continue
                row["doc_ok"] = status == "verified"
                row["business_use"] = bool(fixture or _business_evidence(text))
                row["days_late"] = max(0, ((date.fromisoformat(row["paid_date"]) if row["paid_date"] else AS_OF)
                                            - date.fromisoformat(row["due_date"])).days)
                bill_sources[bill_id].add(filename)
                if key in bills:
                    previous = bills[key]
                    if any(row[k] != previous[k] for k in ("amount_thb", "paid_date", "business_use")):
                        previous["doc_ok"] = False
                        issues.append(f"Conflicting copies of the {row['bill_type']} bill due {row['due_date']}")
                    continue
                bills[key] = row
                if fixture == "phone-bill.pdf":
                    demo_phones.add(bill_id)
        elif proof.eid == "receipts" and status == "verified":
            try:
                parsed = read_statement(data, vendor)
                start, end = date.fromisoformat(parsed.period_start or ""), date.fromisoformat(parsed.period_end or "")
                valid = (parsed.trustworthy and parsed.transactions and parsed.closing_balance is not None
                         and start <= end <= AS_OF and (end - start).days <= 3660
                         and all(start.isoformat() <= tx["date"] <= end.isoformat() and tx["amount"] > 0
                                 for tx in parsed.transactions))
            except (ValueError, OverflowError):
                parsed, valid = None, False
            if valid:
                statements.append((start, end, parsed, doc))
            else:
                detail = "; ".join(parsed.issues) if parsed and parsed.issues else "Missing or inconsistent dates, balances or entries"
                doc.update(status="failed", reason=detail)
                issues.append(f"{filename}: {detail}")
        elif proof.eid in ("land", "gold", "motorbike") and status in ("verified", "checking"):
            claim, ownership = _asset(proof, text, vendor, signature[:16])
            if claim["ownership_claim"] == "business_ownership_unconfirmed":
                doc.update(status="checking", reason="Ownership by the business has not been established")
            claims.append(claim)
            asset_proofs.append(ownership)

    # The scorecard accepts one contiguous interval. Keep the latest consecutive statements,
    # prefer a complete statement to an overlapping extract, and never count an overlap twice.
    txs, coverage = [], []
    window_start = window_end = None
    for start, end, parsed, doc in sorted(statements, key=lambda s: (-s[1].toordinal(), s[0], s[3]["filename"])):
        if window_start is not None and end != window_start - timedelta(days=1):
            reason = ("Statement overlaps evidence already included" if end >= window_start
                      else "Statement is separated from the current coverage by a gap")
            doc.update(status="checking", reason=reason)
            issues.append(reason)
            continue
        window_end = window_end or end
        window_start = start
        for row in parsed.transactions:
            txs.append({**row, "tx_id": f"{vendor}-{start}-{row['tx_id']}"})
    if window_start:
        coverage.append(dict(vendor_id=vendor, coverage_start=window_start.isoformat(), coverage_end=window_end.isoformat()))
    cov = pd.DataFrame(coverage, columns=["vendor_id", "coverage_start", "coverage_end"])
    income, _, audit, _, flags = classify_mixed_account(txs, declarations, as_of=AS_OF)
    sales = income.loc[income["source_type"] == "business_sale"].copy()

    checked = verify_bills(list(bills.values()), roster, demo_phone_bill_ids=demo_phones)
    by_id = {b["bill_id"]: b for b in bills.values()}
    bill_rows = []
    for verified in _records(checked):
        source = by_id[verified["bill_id"]]
        row = {**source, **verified}
        if not source["doc_ok"] or not source["business_use"]:
            reason = ("Business use is not established for this bill" if not source["business_use"]
                      else "The source document failed verification or conflicts with another copy")
            row.update(verified=False, check_reason=reason)
        if row["due_date"] > AS_OF.isoformat() or (row["paid_date"] and row["paid_date"] > AS_OF.isoformat()):
            row.update(verified=False, check_reason="Bill or payment falls after the assessment date")
        bill_rows.append(row)
    for doc in doc_rows:
        rows = [row for row in bill_rows if doc["filename"] in bill_sources[row["bill_id"]]]
        if rows:
            failures = list(dict.fromkeys(row["check_reason"] for row in rows if not row["verified"]))
            if failures:
                doc.update(status="checking" if any(row["verified"] for row in rows) else "failed",
                           reason=" ".join(failures))
    by_filename = {doc["filename"]: doc for doc in doc_rows}
    for duplicate, original in duplicate_sources.items():
        source, copy = by_filename[original], by_filename[duplicate]
        copy.update(holder_match=source["holder_match"], eid=source["eid"], checks=source["checks"])
        if source["status"] in ("failed", "checking"):
            copy.update(status=source["status"], reason=source["reason"])
    accepted_bills = [r for r in bill_rows if r["verified"]]
    _, features = build_features(roster, sales, cov, AS_OF)
    scoring = _records(score_vendors(None, features, accepted_bills))[0]
    score = scoring["score"]
    review = _records(review_payments(sales, [], [], cov, roster, AS_OF, pattern_flags=_records(flags)))[0]
    review["review_reasons"].extend(dict.fromkeys(issues))
    review["review_required"] = bool(review["review_reasons"])
    assets = _records(assess_assets(claims, asset_proofs, roster))
    for asset in assets:
        if asset["ownership_claim"] == "business_ownership_unconfirmed":
            asset.update(collateral_status="business_ownership_unverified")
            asset["notes"].append("Provide an ownership document identifying the asset as business-owned")
        if not asset["collateral_status"].startswith("eligible"):
            asset["lendable_value_thb"] = None
    excluded = audit[(audit["direction"] == "in") & (~audit["tx_id"].isin(sales["tx_id"]))]
    monthly = defaultdict(float)
    for row in sales.itertuples():
        monthly[row.date[:7]] += row.amount
    feature = _records(features)[0]
    return dict(vendor_id=vendor, as_of=AS_OF.isoformat(), score=score,
                band=band_for(score)[0] if score is not None else None, reasons=scoring["reasons"],
                review=review, sales=_records(sales), audit=_records(audit), bills=bill_rows, assets=assets,
                documents=doc_rows, monthly_sales={k: round(v, 2) for k, v in sorted(monthly.items())},
                weights_used=scoring["weights_used"], features=feature,
                factors={k: scoring[f"{k}_points"] for k in ("regularity", "bills", "history")},
                scorecard_version=scoring["scorecard_version"],
                summary=dict(sales_count=len(sales), sales_thb=round(float(sales["amount"].sum()), 2),
                             excluded_inflows_count=len(excluded), excluded_inflows_thb=round(float(excluded["amount"].sum()), 2),
                             verified_bills_count=len(accepted_bills), covered_days=feature["covered_days"]))
