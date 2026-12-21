"""Reconciliation Stage 2 (patch 0083): read bank statements and provider reports (csv / xlsx / xls) into the Bank Event
log and the Provider Transaction log. Re-importing the same file, or an overlapping one, adds nothing twice."""
import csv
import hashlib
import io
import re
from datetime import date, datetime, timedelta

ALIASES = {
    "date": ("posting date", "trans. date", "trans date", "transaction date", "tran date", "date"),
    "value_date": ("value date", "value. date", "valuedate"),
    "description": ("description", "remarks", "narration", "details", "transaction details"),
    "reference": ("reference", "ref", "reference number", "ref. no", "cheque no"),
    "debit": ("debits", "debit", "withdrawals", "withdrawal", "dr", "debit amount", "pay out", "money out", "outflow"),
    "credit": ("credits", "credit", "lodgements", "deposits", "deposit", "cr", "credit amount", "pay in", "money in",
               "inflow"),
    "balance": ("balance", "closing balance", "running balance"),
}
SESSION = re.compile(r"(?<!\d)(\d{30})(?!\d)")
NIP_POS = re.compile(r"NIBSS-NIP-POS/?(\w{8})")
PWT = re.compile(r"(?<!\d)(\d{10})\s*/\s*PWT\b")
BULK = re.compile(r"(\w+?)_(DR|PR|SR)_\d{8}\s+BO INTERSWIT", re.I)
SQUAD = re.compile(r"AUTO PAYOUT SQUAD\s*-\s*(\w+)\s*-", re.I)
PAYER = (re.compile(r"TRANSFER FROM\s+(.+?)(?:-[A-Z ]+-|\s+TO\s+|$)", re.I),
         re.compile(r"\bFROM\s+(.+?)\s+TO\s+SQUAD", re.I),
         re.compile(r"SQUAD SUNGAS COMPANY LIMITED/[^|]*\|\s*(.+)$", re.I),
         # GTBank NIP: <session>-<narration>-<sender bank>-<sender name>
         re.compile(r"\d{30}-.*-[A-Z][A-Z0-9 &]{1,30}-\s*([A-Z][A-Z .,'&]+?)\s*(?:\.\s*(?:VAM Transfer Transaction)?)?$"))
ACCOUNT_NO = re.compile(r"Account\s*(?:Number|No\.?)\s*:?\s*(\d{10})", re.I)
SWEEP = re.compile(r"DAILY (?:SWEEP )?FROM SUNGAS|Recurring Transfer for DAIL|SWEEP SI FRM SUNGAS|STANDING INSTRUCTION DAILY", re.I)
INTERNAL = re.compile(r"INTERNAL|GAPS|OWN ACCOUNT|FIPIB|COB TRF", re.I)
REVERSAL = re.compile(r"^\s*REV(?:/|\s|ERSAL\b)|\bREVERSAL\b|\bREV\s*$", re.I)
CHARGE = re.compile(r"COMMISSION|\bVAT\b|STAMP DUTY|-FEE|\bFEE\b|MAINTENANCE|\bCHARGES?\b|SMS ALERT|SOFT TOKEN", re.I)
PLANT_ALIAS = {"ijuota": "Iju-Otta", "ijuoja": "Iju-Otta", "assese": "Aseese", "asese": "Aseese",
               "okhorom": "Okhuoromi", "okhoroum": "Okhuoromi", "okhoroumi": "Okhuoromi", "umission": "Upper Mission",
               "ekehwaun": "Ekehuan", "idowmina": "Idowina", "osiota": "Osi-Otta"}


def _norm(s):
    return re.sub(r"[^a-z]", "", (s or "").lower())


def rows_from_file(name: str, content: bytes) -> list[list]:
    ext = name.lower().rsplit(".", 1)[-1]
    if ext == "csv":
        text = content.decode("utf-8-sig", errors="replace")
        return [r for r in csv.reader(io.StringIO(text))]
    if ext == "xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        return [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)]
    if ext == "xls":
        import xlrd
        book = xlrd.open_workbook(file_contents=content)
        sh = book.sheet_by_index(0)
        out = []
        for i in range(sh.nrows):
            row = []
            for c in sh.row(i):
                row.append(xlrd.xldate_as_datetime(c.value, book.datemode) if c.ctype == xlrd.XL_CELL_DATE else c.value)
            out.append(row)
        return out
    raise ValueError("Use a .csv, .xlsx or .xls file.")


def to_date(v, mdy=False):
    if v in (None, ""):
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    if isinstance(v, (int, float)):
        return (datetime(1899, 12, 30) + timedelta(days=float(v))).date() if 20000 < v < 80000 else None
    s = str(v).strip().lstrip("'")
    for cand in (s, s.split(" ")[0], s.split("T")[0]):
        fmts = ("%d-%m-%Y", "%d-%b-%Y", "%Y-%m-%d", "%d/%m/%Y", "%d-%b-%y", "%d/%m/%y", "%d %b %Y", "%b %d, %Y %H:%M",
                "%d/%b/%Y")
        for fmt in (("%m/%d/%Y", "%m/%d/%y") + fmts) if mdy else fmts:
            try:
                return datetime.strptime(cand, fmt).date()
            except ValueError:
                continue
    return None


def to_amount(v):
    if v in (None, ""):
        return 0.0
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).replace(",", "").replace("₦", "").strip()
    neg = s.startswith("(") and s.endswith(")")
    try:
        x = float(s.strip("()") or 0)
    except ValueError:
        return 0.0
    return -x if neg else x


def find_header(rows) -> tuple[int, dict]:
    for i, r in enumerate(rows[:80]):
        cells = [str(c or "").strip().lower() for c in r]
        cols = {}
        for key, names in ALIASES.items():
            for j, c in enumerate(cells):
                if c in names and j not in cols.values():
                    cols[key] = j
                    break
        if {"date", "description"} <= cols.keys() and ({"debit", "credit"} <= cols.keys()):
            return i, cols
    raise ValueError("No header row with date, description, debit and credit columns was found.")


def statement_account(rows):
    """Account number printed above the header (Stanbic 'Account Number :', GTBank 'Account No:'), if any."""
    for r in rows[:25]:
        for c in r:
            if c and (m := ACCOUNT_NO.search(str(c))):
                return m.group(1)
    return None


def month_first(values) -> bool:
    """US-style 11/6/2026 (Fidelity exports) vs 6/11/2026: decided per file from dates that can only be one way."""
    first = second = False
    for v in values:
        if isinstance(v, (datetime, date)) or not v:
            continue
        m = re.match(r"\s*'?(\d{1,2})/(\d{1,2})/\d{2,4}", str(v))
        if m:
            first |= int(m.group(1)) > 12
            second |= int(m.group(2)) > 12
    return second and not first


def parse_statement(rows) -> list[dict]:
    """Bank statement rows -> lines. A row with no date continues the previous line's narration."""
    h, cols = find_header(rows)
    out = []
    mdy = month_first(r[cols["date"]] for r in rows[h + 1:] if cols["date"] < len(r))
    for r in rows[h + 1:]:
        get = lambda k: r[cols[k]] if k in cols and cols[k] < len(r) else None  # noqa: E731
        d = to_date(get("date"), mdy)
        text = " ".join(str(get(k) or "").strip() for k in ("description", "reference")).strip()
        if not d:
            if out and text:
                out[-1]["description"] = (out[-1]["description"] + " " + text).strip()
            continue
        dr, cr = abs(to_amount(get("debit"))), abs(to_amount(get("credit")))
        if not dr and not cr:
            continue
        out.append({"posting_date": d, "value_date": to_date(get("value_date"), mdy) or d,
                    "direction": "Credit" if cr else "Debit", "amount": cr or dr,
                    "balance": to_amount(get("balance")) if get("balance") not in (None, "") else None,
                    "description": " ".join(str(get("description") or "").split()),
                    "reference": str(get("reference") or "").strip().lstrip("'") or None})
    for x in out:
        x["description"] = " ".join(x["description"].split())
    return out


def classify(line: dict, plants: list[str]) -> dict:
    t = f"{line['description']} {line.get('reference') or ''}"
    m = SESSION.search(t)
    info = {"session_id": m.group(1) if m else None, "terminal_id": None, "merchant_id": None, "payer_name": None,
            "plant_hint": None, "virtual_account": None}
    if (m := NIP_POS.search(t)):
        info.update(kind="Card settlement", terminal_id=m.group(1).upper())
    elif (m := BULK.search(t)):
        info.update(kind="Card bulk settlement", merchant_id=m.group(1).upper())
    elif (m := SQUAD.search(t)):
        code = m.group(1).upper()
        info.update(kind="Squad payout", **({"merchant_id": code} if len(code) > 10 else {"terminal_id": code}))
    elif (m := PWT.search(t)) and line["direction"] == "Credit":
        info.update(kind="Transfer in", virtual_account=m.group(1))
    elif REVERSAL.search(t):
        info["kind"] = "Reversal"  # 0087b: bank reversals of our own payments are not sales
    elif SWEEP.search(t):
        info["kind"] = "Plant sweep"
        info["plant_hint"] = plant_from_text(t, plants)
    elif line["direction"] == "Debit" and CHARGE.search(t):
        info["kind"] = "Charge"
    elif INTERNAL.search(t):
        info["kind"] = "Internal transfer"
        info["plant_hint"] = plant_from_text(t, plants)
    elif line["direction"] == "Credit":
        info["kind"] = "Transfer in"
        for p in PAYER:
            if (pm := p.search(line["description"])):
                info["payer_name"] = " ".join(pm.group(1).split())[:140]
                break
    else:
        info["kind"] = "Other"
    return info


def plant_from_text(text: str, plants: list[str]):
    n = _norm(text.split("SUNGAS", 1)[-1] if "SUNGAS" in text.upper() else text)
    for alias, base in PLANT_ALIAS.items():
        if alias in n:
            return next((p for p in plants if p.startswith(base)), None)
    best = None
    for p in plants:
        b = _norm(p.replace(" - SCL", ""))
        if b and b in n and (not best or len(b) > len(_norm(best))):
            best = p
    return best


def line_keys(account: str, lines: list[dict]) -> list[str]:
    """Stable key per line: same statement line -> same key, however often the file is imported."""
    seen, keys = {}, []
    for x in lines:
        base = "|".join(str(v) for v in (account, x["posting_date"], x["value_date"], x["direction"],
                                          f"{x['amount']:.2f}", "" if x["balance"] is None else f"{x['balance']:.2f}",
                                          x["description"]))
        n = seen.get(base, 0)
        seen[base] = n + 1
        keys.append(hashlib.sha1(f"{base}|{n}".encode()).hexdigest()[:20])
    return keys


SQUAD_COLS = ("terminal_id", "transaction_reference", "amount", "payment_method", "created_at_ng", "status")


def parse_squad_report(rows) -> list[dict]:
    head = [str(c or "").strip().lower() for c in rows[0]]
    if not set(SQUAD_COLS) <= set(head):
        raise ValueError("This is not a Squad transaction report (columns terminal_id, transaction_reference, amount, "
                         "payment_method, created_at_ng, status are expected).")
    ix = {c: i for i, c in enumerate(head)}
    g = lambda r, c: (r[ix[c]] if c in ix and ix[c] < len(r) else None)  # noqa: E731
    out = []
    for r in rows[1:]:
        ref = str(g(r, "transaction_reference") or "").strip()
        if not ref:
            continue
        ts = g(r, "created_at_ng")
        when = ts if isinstance(ts, datetime) else None
        if not when and ts:
            try:
                when = datetime.strptime(str(ts).strip(), "%b %d, %Y %H:%M")
            except ValueError:
                when = None
        method = str(g(r, "payment_method") or "").strip().lower()
        out.append({"reference": ref[:140], "terminal_id": str(g(r, "terminal_id") or "").strip().upper() or None,
                    "merchant_id": str(g(r, "merchant_id") or "").strip() or None,
                    "rrn": str(g(r, "rrn") or "").strip() or None, "amount": abs(to_amount(g(r, "amount"))),
                    "method": "Card" if method == "card" else "Transfer" if "virtual" in method else method.title() or "Other",
                    "txn_time": when, "txn_date": when.date() if when else None,
                    "status": str(g(r, "status") or "").strip().lower() or None,
                    "virtual_account": str(g(r, "virtual_account_number") or "").strip() or None,
                    "sender_name": str(g(r, "virtual_account_sender_name") or g(r, "cardholder_name") or "").strip()[:140] or None,
                    "sender_bank": str(g(r, "virtual_account_sender_bank_name") or "").strip()[:140] or None})
    return out


# ---------------------------------------------------------------- Frappe side

def run_import(import_name: str):
    import frappe
    name = import_name
    doc = frappe.get_doc("Sungas Statement Import", name)
    try:
        f = frappe.get_doc("File", {"file_url": doc.file})
        content = f.get_content()
        rows = rows_from_file(f.file_name or doc.file, content if isinstance(content, bytes) else content.encode())
        new, dup, first, last = (_import_statement if doc.import_type == "Bank statement" else _import_squad)(doc, rows)
        doc.db_set({"status": "Imported", "new_lines": new, "duplicates": dup, "rows_read": new + dup,
                    "period_from": first, "period_to": last,
                    "log": f"{new} new line(s), {dup} already in the log."})
    except Exception as e:  # noqa: BLE001
        doc.db_set({"status": "Failed", "log": str(e)[:1000]})
        frappe.log_error(title=f"Statement import {name}")
    frappe.db.commit()


def _bulk(doctype, records, key="name"):
    import frappe
    if not records:
        return 0, 0
    names = [r[key] for r in records]
    have = set()
    for i in range(0, len(names), 1000):
        have |= set(frappe.get_all(doctype, filters={"name": ["in", names[i:i + 1000]]}, pluck="name"))
    fresh = [r for r in records if r[key] not in have]
    if fresh:
        now = frappe.utils.now()
        fields = list(fresh[0].keys()) + ["creation", "modified", "owner", "modified_by", "docstatus"]
        user = frappe.session.user
        frappe.db.bulk_insert(doctype, fields, [list(r.values()) + [now, now, user, user, 0] for r in fresh],
                              ignore_duplicates=True)
    return len(fresh), len(records) - len(fresh)


def _import_statement(doc, rows):
    import frappe
    printed = statement_account(rows)
    if printed and printed != doc.collection_account:
        raise ValueError(f"This file is the statement for account {printed}, not {doc.collection_account}. "
                         "Pick the right Collection Account and import again.")
    lines = parse_statement(rows)
    plants = frappe.get_all("Warehouse", filters={"is_group": 0}, pluck="name")
    chan = {}
    for c in frappe.get_all("Sungas Payment Channel", fields=["terminal_id", "virtual_account", "plant"]):
        for k in (c.terminal_id, c.virtual_account):
            if k:
                chan[k] = c.plant
    acct_plants = frappe.get_all("Sungas Collection Account Plant", filters={"parent": doc.collection_account}, pluck="plant")
    recs = []
    for k, x in zip(line_keys(doc.collection_account, lines), lines):
        c = classify(x, plants)
        plant = chan.get(c["terminal_id"]) or chan.get(c["virtual_account"]) or c["plant_hint"] or (acct_plants[0] if len(acct_plants) == 1 else None)
        recs.append({"name": k, "collection_account": doc.collection_account, "posting_date": x["posting_date"],
                     "value_date": x["value_date"], "direction": x["direction"], "amount": x["amount"],
                     "balance": x["balance"], "description": x["description"][:1000], "reference": x["reference"],
                     "session_id": c["session_id"], "terminal_id": c["terminal_id"], "merchant_id": c["merchant_id"],
                     "payer_name": c["payer_name"], "virtual_account": c["virtual_account"], "kind": c["kind"], "plant": plant, "import_ref": doc.name,
                     "match_status": "Not for matching" if c["kind"] in ("Charge", "Internal transfer", "Reversal", "Plant sweep")
                     else "Unmatched"})
    new, dup = _bulk("Sungas Bank Event", recs)
    ds = [x["posting_date"] for x in lines]
    return new, dup, min(ds) if ds else None, max(ds) if ds else None


def _import_squad(doc, rows):
    import frappe
    txns = parse_squad_report(rows)
    chan = {c.terminal_id: c for c in frappe.get_all("Sungas Payment Channel", filters={"terminal_id": ["is", "set"]},
                                                      fields=["terminal_id", "plant", "pos_profile"])}
    recs = []
    for t in txns:
        c = chan.get(t["terminal_id"])
        recs.append({"name": hashlib.sha1(f"{doc.provider}|{t['reference']}".encode()).hexdigest()[:20],
                     "provider": doc.provider, **{k: t[k] for k in ("reference", "terminal_id", "merchant_id", "rrn",
                                                                    "amount", "method", "txn_time", "txn_date", "status",
                                                                    "virtual_account", "sender_name", "sender_bank")},
                     "plant": c.plant if c else None, "pos_profile": c.pos_profile if c else None, "import_ref": doc.name})
    new, dup = _bulk("Sungas Provider Transaction", recs)
    ds = [t["txn_date"] for t in txns if t["txn_date"]]
    return new, dup, min(ds) if ds else None, max(ds) if ds else None
