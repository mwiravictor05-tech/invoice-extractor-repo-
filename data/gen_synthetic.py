#!/usr/bin/env python3
"""Dependency-free synthetic invoice/receipt generator.

Produces varied layouts, currencies, date formats, locale number formatting, line-item
styles, and randomly-missing fields — so a model must learn to *normalize* (dates -> ISO,
money -> float) rather than copy. Each item's ground truth is kept consistent with what the
document shows.

Standalone preview:  python gen_synthetic.py 3
Used by make_dataset.py via generate(n, seed, noise).
"""
import random
import sys
from datetime import date, timedelta

CURRENCIES = [  # (ISO code, symbol, number-locale)
    ("USD", "$", "us"), ("EUR", "€", "eu"), ("GBP", "£", "us"),
    ("CAD", "CA$", "us"), ("AUD", "A$", "us"),
]
VENDORS = [
    "ACME Supplies Ltd", "Northwind Traders", "Globex Industrial", "Hanseatic Imports",
    "Pine State Hardware", "Orbit Software GmbH", "Riverside Catering", "Meridian Logistics",
    "Sunrise Stationery", "Delta Print Works", "Blue Fox Diner", "Luz y Agua SA",
]
CUSTOMERS = [
    "Nord Cafe", "Taller Gomez", "Bright Media", "City Hospital", "Green Fields Co",
    "Apex Retail", "Harbor Books", "Volta Energy", "Summit Dental", "Cobalt Studios",
]
STREETS = ["Harbor Rd", "Market St", "5th Avenue", "Industrial Park", "Koenigsallee",
           "Rue de Rivoli", "Queen St", "Bahnhofstrasse", "Oak Lane", "Maple Drive"]
CITIES = ["Bristol", "Leeds", "Portland", "Hamburg", "Lyon", "Toronto", "Sydney",
          "Austin", "Rotterdam", "Milan"]
ITEMS = [  # (description, min_unit_price, max_unit_price)
    ("Espresso Beans 1kg", 8, 22), ("Milk Frother", 25, 60), ("A4 Paper Ream", 3, 9),
    ("USB-C Cable", 5, 19), ("Office Chair", 70, 220), ("Consulting Hour", 60, 180),
    ("Logo Design", 150, 600), ("Cleaning Service", 40, 120), ("Laptop Stand", 18, 55),
    ("Notebook Pack", 4, 12), ("Monitor 27in", 120, 380), ("Delivery Fee", 5, 40),
    ("Toner Cartridge", 35, 95), ("Water Cooler Rental", 15, 45),
]
PAY_TERMS = [None, "Net 15", "Net 30", "Net 60", "Due on receipt", "2/10 Net 30"]
DATE_FORMATS = ["%d %b %Y", "%Y-%m-%d", "%b %d, %Y", "%d/%m/%Y"]


def _fmt_money(x, loc):
    s = f"{x:,.2f}"
    if loc == "eu":
        s = s.replace(",", "\x01").replace(".", ",").replace("\x01", ".")
    return s


def _fmt_date(d, fmt):
    return d.strftime(fmt).lstrip("0").replace(" 0", " ") if fmt != "%Y-%m-%d" else d.strftime(fmt)


def _taxid():
    return random.choice(["GB", "DE", "FR", "VAT", "EIN"]) + str(random.randint(10000000, 999999999))


def _empty_record():
    return {
        "invoice_number": None, "invoice_date": None, "due_date": None, "currency": None,
        "vendor": {"name": None, "address": None, "tax_id": None},
        "bill_to": {"name": None, "address": None},
        "line_items": [], "subtotal": None, "tax": None, "total": None, "payment_terms": None,
    }


def _noisify(text, p):
    if p <= 0:
        return text
    out = []
    for ch in text:
        if ch.isalnum() and random.random() < p:
            out.append(random.choice("O0lI1 "))  # mild OCR-style corruption
        else:
            out.append(ch)
    return "".join(out)


def _one(noise):
    code, sym, loc = random.choice(CURRENCIES)
    rec = _empty_record()
    rec["currency"] = code
    receipt = random.random() < 0.4  # 40% terse receipts, 60% full invoices

    # vendor
    rec["vendor"]["name"] = random.choice(VENDORS)
    if random.random() < (0.5 if receipt else 0.85):
        rec["vendor"]["address"] = f"{random.randint(1, 99)} {random.choice(STREETS)}, {random.choice(CITIES)}"
    if not receipt and random.random() < 0.6:
        rec["vendor"]["tax_id"] = _taxid()

    # identifiers / dates
    inv_date = date(2023, 1, 1) + timedelta(days=random.randint(0, 1000))
    rec["invoice_date"] = inv_date.isoformat()
    fmt = random.choice(DATE_FORMATS)
    if not receipt:
        rec["invoice_number"] = random.choice(["INV-", "#", "2024/A/", "F"]) + str(random.randint(100, 99999))
        if random.random() < 0.7:
            due = inv_date + timedelta(days=random.choice([15, 30, 60]))
            rec["due_date"] = due.isoformat()
        rec["payment_terms"] = random.choice(PAY_TERMS)
        if random.random() < 0.7:
            rec["bill_to"]["name"] = random.choice(CUSTOMERS)
            if random.random() < 0.6:
                rec["bill_to"]["address"] = f"{random.randint(1, 99)} {random.choice(STREETS)}, {random.choice(CITIES)}"

    # line items
    n = random.randint(1, 7)
    items = []
    for _ in range(n):
        desc, lo, hi = random.choice(ITEMS)
        unit = round(random.uniform(lo, hi), 2)
        if receipt:
            amount = unit
            items.append({"description": desc, "quantity": None, "unit_price": None, "amount": amount})
        else:
            qty = random.randint(1, 5)
            amount = round(qty * unit, 2)
            items.append({"description": desc, "quantity": qty, "unit_price": unit, "amount": amount})
    rec["line_items"] = items
    subtotal = round(sum(i["amount"] for i in items), 2)

    if receipt:
        rec["total"] = subtotal
    else:
        rec["subtotal"] = subtotal
        rate = random.choice([0, 0.05, 0.07, 0.10, 0.20, 0.21])
        if rate:
            rec["tax"] = round(subtotal * rate, 2)
        rec["total"] = round(subtotal + (rec["tax"] or 0), 2)

    doc = _render(rec, sym, code, loc, fmt, receipt)
    return _noisify(doc, noise), rec


def _render(rec, sym, code, loc, fmt, receipt):
    use_symbol = random.random() < 0.6
    cur = sym if use_symbol else code
    L = []
    L.append(rec["vendor"]["name"])
    if rec["vendor"]["address"]:
        L.append(rec["vendor"]["address"])
    if rec["vendor"]["tax_id"]:
        L.append(f"VAT: {rec['vendor']['tax_id']}")

    header = []
    if rec["invoice_number"]:
        header.append(f"Invoice {rec['invoice_number']}")
    header.append(f"Date: {_fmt_date(date.fromisoformat(rec['invoice_date']), fmt)}")
    if rec["due_date"]:
        header.append(f"Due: {_fmt_date(date.fromisoformat(rec['due_date']), fmt)}")
    L.append("   ".join(header))

    if rec["bill_to"]["name"]:
        bt = "Bill To: " + rec["bill_to"]["name"]
        if rec["bill_to"]["address"]:
            bt += ", " + rec["bill_to"]["address"]
        L.append(bt)
    L.append("")

    style = random.choice(["qty_at", "table", "dots"])
    for it in rec["line_items"]:
        amt = _fmt_money(it["amount"], loc)
        if it["quantity"] is not None and style == "qty_at":
            L.append(f"{it['quantity']} x {it['description']} @ {_fmt_money(it['unit_price'], loc)}   {amt}")
        elif it["quantity"] is not None and style == "table":
            L.append(f"{it['description']:<24}{it['quantity']:>3}  {_fmt_money(it['unit_price'], loc):>9}  {amt:>9}")
        else:
            L.append(f"{it['description']} {'.' * max(3, 28 - len(it['description']))} {amt}")

    if rec["subtotal"] is not None:
        L.append(f"Subtotal {_fmt_money(rec['subtotal'], loc)}")
    if rec["tax"] is not None:
        L.append(f"Tax {_fmt_money(rec['tax'], loc)}")
    total_line = f"Total {cur} {_fmt_money(rec['total'], loc)}" if use_symbol is False else f"Total {cur}{_fmt_money(rec['total'], loc)}"
    L.append(total_line)
    if rec["payment_terms"]:
        L.append(f"Terms: {rec['payment_terms']}")
    return "\n".join(x for x in L if x is not None)


def generate(n, seed=7, noise=0.0):
    random.seed(seed)
    return [_one(noise) for _ in range(n)]


if __name__ == "__main__":
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    from common import minify
    for doc, rec in generate(k, seed=random.randint(0, 9999)):
        print("=" * 60)
        print(doc)
        print("-> ", minify(rec))
