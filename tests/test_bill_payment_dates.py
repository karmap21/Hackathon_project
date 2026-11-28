import unittest
from datetime import date

from views.verify import Proof, bill_rows, payments_in


class BillPaymentDateTests(unittest.TestCase):
    def test_due_date_payments_reach_the_score_and_export(self):
        for line in (
            "Due 15/05/2026 Paid 15/05/2026 THB 510.00",
            "Due 15/05/2026 15/05/2026 Paid THB 510.00",
            "Payment due 15/05/2026\nPayment posted 15/05/2026",
        ):
            with self.subTest(line=line):
                payment, = payments_in(line, as_of=date(2026, 5, 20))
                proof = Proof("elec", "verified", "bill.pdf", "upload", payments=[payment])
                row, = bill_rows([proof], "shop")
                self.assertEqual(row["paid_date"], "2026-05-15")
                self.assertTrue(row["on_time"])
                self.assertEqual(row["days_late"], 0)
                self.assertEqual(proof.on_time_share, 1.0)

    def test_other_payment_outcomes(self):
        for detail, paid, on_time, late in (
            ("Paid 14/05/2026", date(2026, 5, 14), True, 0),
            ("Paid 17/05/2026", date(2026, 5, 17), False, 2),
            ("Unpaid", None, False, 5),
            ("Not paid as of 15/05/2026", None, False, 5),
            ("Paid", None, False, 5),
        ):
            with self.subTest(detail=detail):
                payment, = payments_in(f"Due 15/05/2026 {detail}", as_of=date(2026, 5, 20))
                self.assertEqual((payment.paid, payment.on_time, payment.days_late), (paid, on_time, late))
