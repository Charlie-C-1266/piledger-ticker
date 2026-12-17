# Host-side tests for the pure ticker logic: python3 -m unittest discover tests
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "lib"))

import ticker  # noqa: E402

SUMMARY = {
    "total": 23456.78,
    "assets": 30000.0,
    "debts": 6543.22,
    "base_currency": "GBP",
    "missing_rates": [],
}

ACCOUNTS = [
    {"id": 3, "name": "Mortgage", "type": "loan", "currency": "GBP", "current_balance": 150000.0,
     "closed": False, "counts_to_net_worth": True, "low_balance": None, "last_updated": "2026-12-01T09:00:00"},
    {"id": 1, "name": "Everyday", "type": "current", "currency": "GBP", "current_balance": 812.5,
     "closed": False, "counts_to_net_worth": True,
     "low_balance": {"date": "2026-12-24", "balance": -20.0}, "last_updated": "2026-12-16T10:00:00"},
    {"id": 2, "name": "Old ISA", "type": "savings", "currency": "GBP", "current_balance": 1.0,
     "closed": True, "counts_to_net_worth": True, "low_balance": None, "last_updated": None},
    {"id": 4, "name": "Pension", "type": "invest", "currency": "EUR", "current_balance": 42000.0,
     "closed": False, "counts_to_net_worth": False, "low_balance": None, "last_updated": None},
]


class FormatTests(unittest.TestCase):
    def test_fmt_money(self):
        self.assertEqual(ticker.fmt_money(1234567.891, "GBP"), "£1,234,567.89")
        self.assertEqual(ticker.fmt_money(-5.5, "USD"), "-$5.50")
        self.assertEqual(ticker.fmt_money(999.5, "GBP", pence=False), "£1,000")
        self.assertEqual(ticker.fmt_money(12, "CHF"), "CHF 12.00")
        self.assertEqual(ticker.fmt_money(None, "GBP"), "£--")
        self.assertEqual(ticker.fmt_money(12, "GBP", hidden=True), "£****")

    def test_fit_money_degrades(self):
        self.assertEqual(ticker.fit_money(123.45, "GBP", 8), "£123.45")
        self.assertEqual(ticker.fit_money(1234.56, "GBP", 8), "£1,235")
        self.assertEqual(ticker.fit_money(150000, "GBP", 8), "£150,000")
        self.assertEqual(ticker.fit_money(1234567, "GBP", 8), "£1.23M")
        self.assertEqual(ticker.fit_money(-12345678, "GBP", 8), "-£12.35M")
        for v in (0, 0.01, 99999.99, 999999, -1234567.8):
            self.assertLessEqual(len(ticker.fit_money(v, "GBP", 8)), 8, v)

    def test_wrap(self):
        self.assertEqual(ticker.wrap("Token rejected: mint a new one"), ["Token rejected:", "mint a new one"])
        self.assertEqual(ticker.wrap("x" * 20), ["x" * 16, "xxxx"])


class ScreenTests(unittest.TestCase):
    def test_build_screens(self):
        screens = ticker.build_screens(SUMMARY, ACCOUNTS)
        self.assertEqual([s.title for s in screens], ["Net worth", "Everyday", "Pension", "Mortgage"])
        nw = screens[0]
        self.assertEqual(nw.big, "£23,457")
        self.assertEqual(nw.lines, ["Assets £30,000", "Debts £6,543.22"])

        everyday = screens[1]
        self.assertTrue(everyday.alert)
        self.assertEqual(everyday.lines, ["LOW by 12-24", "Current"])

        pension = screens[2]
        self.assertEqual(pension.big, "€42,000")
        self.assertEqual(pension.lines, ["Investment", "Set aside"])

        mortgage = screens[3]
        self.assertEqual(mortgage.lines, ["Loan owed", "Upd 2026-12-01"])

    def test_every_line_fits_the_display(self):
        for hidden in (False, True):
            for s in ticker.build_screens(SUMMARY, ACCOUNTS, hidden=hidden):
                self.assertLessEqual(len(s.big), ticker.BIG_CHARS, s)
                for line in s.lines:
                    self.assertLessEqual(len(line), ticker.LINE_CHARS, s)

    def test_filters(self):
        screens = ticker.build_screens(SUMMARY, ACCOUNTS, account_ids=[4])
        self.assertEqual([s.title for s in screens], ["Net worth", "Pension"])
        self.assertEqual(len(ticker.build_screens(SUMMARY, ACCOUNTS, show_accounts=False)), 1)

    def test_hidden_and_missing_rates(self):
        s = ticker.net_worth_screen(dict(SUMMARY, missing_rates=["USD"]), hidden=True)
        self.assertEqual(s.big, "£****")
        self.assertTrue(s.alert)
        self.assertEqual(s.lines[0], "No FX USD")


if __name__ == "__main__":
    unittest.main()
