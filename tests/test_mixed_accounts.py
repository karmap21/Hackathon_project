"""Rishabh's checks for mixed personal accounts (no merchant records).

The fixture below is a small synthetic stand-in until Diya adds mixed-account
data. All refs are pseudonymous. Run: python -m unittest tests.test_mixed_accounts
"""
import unittest
from datetime import date, timedelta
from random import Random

from src.ingest import IngestError
from src.mixed_accounts import classify_mixed_account

START, AS_OF = date(2026, 5, 1), date(2026, 10, 31)


class Builder:
    def __init__(self):
        self.rows, self.declared = [], []

    def tx(self, vendor, day, direction, amount, ref, kind="personal", memo=""):
        self.rows.append(dict(tx_id=f"X{len(self.rows):05d}", vendor_id=vendor, date=day.isoformat(),
                              direction=direction, amount=amount, counterparty_ref=ref,
                              counterparty_kind=kind, memo=memo))

    def declare(self, vendor, ref, role, verified=False):
        self.declared.append(dict(vendor_id=vendor, counterparty_ref=ref, declared_role=role,
                                  verification_status="verified" if verified else "declared"))


def every(days, start=START, end=AS_OF):
    day = start
    while day <= end:
        yield day
        day += timedelta(days=days)


def build():
    rng, b = Random(7), Builder()
    # W1: construction worker paid weekly by a verified site manager, mum sends money monthly.
    for i, day in enumerate(every(7, START + timedelta(days=4))):
        b.tx("W1", day, "in", 2600 + rng.choice((-100, 0, 100)), "EMP-1", memo="ค่าแรง")
    for day in every(30):
        b.tx("W1", day, "in", 1000, "MUM-1", memo="แม่ให้")
        b.tx("W1", day + timedelta(days=2), "out", 3500, "LANDLORD-1", memo="rent")
    b.tx("W1", date(2026, 6, 10), "in", 5000, "OWN-1", kind="own_account")
    b.declare("W1", "EMP-1", "employer", verified=True)
    b.declare("W1", "MUM-1", "family")

    # W2: a friend sends ฿3,000 weekly and gets it back the next day. Declared as an employer.
    for day in every(7):
        b.tx("W2", day, "in", 3000, "FRIEND-1")
        b.tx("W2", day + timedelta(days=1), "out", 3000, "FRIEND-1")
    b.declare("W2", "FRIEND-1", "employer")

    # W3: genuine-looking weekly pay, but the employer is only declared, not verified.
    for day in every(7, START + timedelta(days=2)):
        b.tx("W3", day, "in", 2400, "EMP-3", memo="เงินเดือน")
    b.declare("W3", "EMP-3", "employer")

    # W4: undeclared large weekly payer that appeared 40 days before the application.
    for day in every(7, START):
        b.tx("W4", day, "in", 150, f"CUST-W4-{day.isoformat()}")
    for day in every(7, AS_OF - timedelta(days=40)):
        b.tx("W4", day, "in", 6000, "NEW-1")

    # V1: noodle vendor with no merchant QR. Customers, a supplier and a part-time helper.
    customer = 0
    for day in every(1):
        for _ in range(rng.randint(6, 12)):
            customer += 1
            b.tx("V1", day, "in", rng.choice((50, 60, 70, 80)), f"C{customer:05d}")
    for day in every(3):
        b.tx("V1", day, "out", 1800, "MARKET-1", kind="merchant", memo="ค่าของ ตลาด")
    for day in every(7):
        b.tx("V1", day, "out", 2000, "HELPER-1")
        b.tx("V1", day, "out", 300, "SHOP-7", kind="merchant", memo="")
    b.tx("V1", date(2026, 8, 1), "in", 20000, "BANK-1", kind="lender")
    b.declare("V1", "HELPER-1", "staff")
    return b


class MixedAccountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b = build()
        cls.income, cls.expenses, cls.audit, cls.cps, cls.flags = classify_mixed_account(
            b.rows, b.declared, AS_OF.isoformat())
        cls.by_vendor = cls.income.groupby(["vendor_id", "source_type"])["amount"].sum().to_dict()

    def role(self, vendor, ref):
        return self.cps.set_index(["vendor_id", "counterparty_ref"]).loc[(vendor, ref), "counterparty_role"]

    def test_verified_wages_count_family_and_own_money_do_not(self):
        self.assertEqual(self.role("W1", "EMP-1"), "employer")
        self.assertGreater(self.by_vendor[("W1", "wage_income")], 60000)
        self.assertEqual(set(self.income.loc[self.income["vendor_id"] == "W1", "source_type"]), {"wage_income"})
        labels = self.audit.set_index("tx_id")
        mum = self.audit[(self.audit["vendor_id"] == "W1") & (self.audit["counterparty_ref"] == "MUM-1")]
        self.assertTrue((mum["classification"] == "personal_transfer").all())
        own = self.audit[self.audit["counterparty_ref"] == "OWN-1"]
        self.assertEqual(own["classification"].tolist(), ["own_transfer"])
        self.assertTrue(len(labels))

    def test_friend_posing_as_employer_is_caught(self):
        self.assertNotIn(("W2", "wage_income"), self.by_vendor)
        flags = set(self.flags.loc[self.flags["vendor_id"] == "W2", "flag"])
        self.assertIn("round_trip", flags)
        self.assertIn("declared_role_mismatch", flags)

    def test_declared_but_unverified_employer_is_not_counted_yet(self):
        self.assertEqual(self.role("W3", "EMP-3"), "employer_unverified")
        self.assertNotIn(("W3", "wage_income"), self.by_vendor)
        self.assertTrue((self.audit.loc[self.audit["vendor_id"] == "W3", "classification"]
                         == "wage_income_unverified").all())
        self.assertTrue(self.flags[self.flags["vendor_id"] == "W3"].empty)

    def test_new_large_regular_payer_is_flagged_and_excluded(self):
        self.assertIn(self.role("W4", "NEW-1"), ("unresolved", "family"))
        new = self.flags[(self.flags["vendor_id"] == "W4") & (self.flags["counterparty_ref"] == "NEW-1")]
        self.assertIn("new_regular_payer", set(new["flag"]))
        self.assertGreater(self.by_vendor[("W4", "business_sale")], 0)  # the small customers still count

    def test_vendor_customers_suppliers_and_staff(self):
        vendor = self.audit[self.audit["vendor_id"] == "V1"]
        sales = vendor[(vendor["direction"] == "in") & (vendor["classification"] == "business_sale")]
        self.assertGreater(len(sales), 1000)
        loan = vendor[vendor["counterparty_ref"] == "BANK-1"]
        self.assertEqual(loan["classification"].tolist(), ["loan_received"])
        exp = self.expenses[self.expenses["vendor_id"] == "V1"].groupby("source_type")["amount"].sum()
        self.assertIn("supplier_purchase", exp.index)
        self.assertIn("staff_wages", exp.index)
        shop = vendor[vendor["counterparty_ref"] == "SHOP-7"]
        self.assertTrue((shop["classification"] == "personal_spending").all())
        self.assertTrue(self.flags[self.flags["vendor_id"] == "V1"].empty)

    def test_income_ledger_matches_accepted_sales_shape(self):
        self.assertEqual(list(self.income.columns), ["tx_id", "vendor_id", "date", "amount", "source_type"])
        self.assertTrue(set(self.income["source_type"]) <= {"business_sale", "wage_income"})
        self.assertFalse(self.income["tx_id"].duplicated().any())


class PayersToConfirmTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.mixed_accounts import payers_to_confirm
        cls.b = build()
        cls.result = classify_mixed_account(cls.b.rows, cls.b.declared, AS_OF.isoformat())
        cls.items = {(i["vendor_id"], i["counterparty_ref"]): i for i in payers_to_confirm(cls.result[3])}

    def test_asks_about_unconfirmed_pay_only(self):
        self.assertEqual(set(self.items), {("W3", "EMP-3"), ("W4", "NEW-1")})

    def test_declared_employer_only_needs_proof(self):
        w3 = self.items[("W3", "EMP-3")]
        self.assertTrue(w3["declared"])
        self.assertEqual(w3["label"], "เงินเดือน")
        self.assertAlmostEqual(w3["monthly_amount_thb"], 2400 * 30.44 / 7, delta=600)

    def test_cheats_and_confirmed_employers_are_not_asked(self):
        self.assertNotIn(("W2", "FRIEND-1"), self.items)   # money sent back: goes to review instead
        self.assertNotIn(("W1", "EMP-1"), self.items)      # already verified

    def test_verified_answer_makes_wages_count(self):
        answer = dict(vendor_id="W3", counterparty_ref="EMP-3", declared_role="employer",
                      verification_status="verified", evidence_ref="employer-letter.pdf")
        income = classify_mixed_account(self.b.rows, self.b.declared + [answer], AS_OF.isoformat())[0]
        self.assertGreater(income.loc[income["vendor_id"] == "W3", "amount"].sum(), 0)
        self.assertEqual(set(income.loc[income["vendor_id"] == "W3", "source_type"]), {"wage_income"})


class InputTests(unittest.TestCase):
    def test_rejects_bad_direction(self):
        row = dict(tx_id="1", vendor_id="V", date="2026-05-01", direction="sideways", amount=10,
                   counterparty_ref="A", counterparty_kind="personal", memo="")
        with self.assertRaises(IngestError):
            classify_mixed_account([row])

    def test_empty(self):
        income, *_ = classify_mixed_account([])
        self.assertTrue(income.empty)


if __name__ == "__main__":
    unittest.main()
