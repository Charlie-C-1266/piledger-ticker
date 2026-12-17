# Pure logic for the ticker: money formatting and building the screens that
# rotate on the display. No hardware imports, so it runs (and is tested) on
# CPython as well as MicroPython.

SYMBOLS = {"GBP": "£", "EUR": "€", "USD": "$", "AUD": "$", "CAD": "$", "NZD": "$"}

TYPE_ORDER = {"current": 0, "savings": 1, "invest": 2, "credit": 3, "loan": 4}
TYPE_LABEL = {
    "current": "Current",
    "savings": "Savings",
    "invest": "Investment",
    "credit": "Credit card",
    "loan": "Loan",
}
DEBT_TYPES = ("credit", "loan")

LINE_CHARS = 16  # 128px / 8px font
BIG_CHARS = 8  # 128px / 16px (2x font)


class Screen:
    def __init__(self, title, big, lines=None, alert=False):
        self.title = title
        self.big = big
        self.lines = lines or []
        self.alert = alert  # True: highlight the first line (e.g. low balance)

    def __repr__(self):
        return "Screen(%r, %r, %r, alert=%r)" % (self.title, self.big, self.lines, self.alert)


def _group(n):
    """1234567 -> '1,234,567' (MicroPython has no '{:,}')."""
    s = str(n)
    out = ""
    while len(s) > 3:
        out = "," + s[-3:] + out
        s = s[:-3]
    return s + out


def _prefix(currency):
    sym = SYMBOLS.get(currency)
    return sym if sym else (currency or "") + " "


def fmt_money(amount, currency="GBP", pence=True, hidden=False):
    prefix = _prefix(currency)
    if hidden:
        return prefix + "****"
    if amount is None:
        return prefix + "--"
    sign = "-" if amount < 0 else ""
    cents = int(round(abs(amount) * 100))
    if pence:
        body = "%s.%02d" % (_group(cents // 100), cents % 100)
    else:
        body = _group((cents + 50) // 100)
    return sign + prefix + body


def _fmt_short(amount, currency):
    """Abbreviated form: £123.4k, £1.23M."""
    sign = "-" if amount < 0 else ""
    a = abs(amount)
    if a >= 1000000:
        body = "%.2fM" % (a / 1000000)
    else:
        body = "%.1fk" % (a / 1000)
    return sign + _prefix(currency) + body


def fit_money(amount, currency, max_chars, hidden=False):
    """The most precise rendering of amount that fits in max_chars."""
    if hidden or amount is None:
        return fmt_money(amount, currency, hidden=hidden)
    for pence in (True, False):
        s = fmt_money(amount, currency, pence=pence)
        if len(s) <= max_chars:
            return s
    return _fmt_short(amount, currency)


def wrap(text, width=LINE_CHARS, max_lines=2):
    words = str(text).split()
    lines = []
    cur = ""
    for w in words:
        while len(w) > width:
            if cur:
                lines.append(cur)
                cur = ""
            lines.append(w[:width])
            w = w[width:]
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:max_lines]


def _labelled(label, amount, currency, hidden):
    room = LINE_CHARS - len(label) - 1
    return label + " " + fit_money(amount, currency, room, hidden)


def net_worth_screen(summary, hidden=False):
    cur = summary.get("base_currency", "GBP")
    lines = [
        _labelled("Assets", summary.get("assets"), cur, hidden),
        _labelled("Debts", summary.get("debts"), cur, hidden),
    ]
    alert = False
    missing = summary.get("missing_rates") or []
    if missing:
        # Totals skip accounts in currencies with no exchange rate set.
        lines = [("No FX " + ",".join(missing))[:LINE_CHARS], lines[0]]
        alert = True
    return Screen("Net worth", fit_money(summary.get("total"), cur, BIG_CHARS, hidden), lines, alert)


def account_screen(acct, hidden=False):
    cur = acct.get("currency", "GBP")
    atype = acct.get("type", "")
    label = TYPE_LABEL.get(atype, atype.capitalize())
    if atype in DEBT_TYPES:
        label += " owed"
    lines = [label[:LINE_CHARS]]
    alert = False
    low = acct.get("low_balance")
    updated = acct.get("last_updated") or ""
    if low:
        # Projected to drop below the "Warn me below" amount (or zero).
        lines.insert(0, ("LOW by " + str(low.get("date", ""))[5:10])[:LINE_CHARS])
        alert = True
    elif acct.get("counts_to_net_worth") is False:
        lines.append("Set aside")
    elif updated:
        lines.append("Upd " + updated[:10])
    big = fit_money(acct.get("current_balance"), cur, BIG_CHARS, hidden)
    return Screen(str(acct.get("name", "?"))[:LINE_CHARS], big, lines[:2], alert)


def build_screens(summary, accounts, hidden=False, show_accounts=True, account_ids=None):
    screens = []
    if summary is not None:
        screens.append(net_worth_screen(summary, hidden))
    if show_accounts and accounts:
        chosen = [
            a
            for a in accounts
            if not a.get("closed")
            and (not account_ids or a.get("id") in account_ids)
        ]
        chosen.sort(key=lambda a: (TYPE_ORDER.get(a.get("type"), 9), str(a.get("name", "")).lower()))
        for a in chosen:
            screens.append(account_screen(a, hidden))
    return screens


def message_screen(title, big, message=""):
    return Screen(title[:LINE_CHARS], big[:LINE_CHARS], wrap(message), alert=False)
