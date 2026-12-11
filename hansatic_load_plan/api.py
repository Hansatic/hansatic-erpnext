import csv
import io
import re

import frappe
from frappe import _
from frappe.utils import cint, flt, now_datetime

DEFAULT_ORIGIN = "https://hansatic.com"
DOCTYPES = ("Quotation", "Sales Order", "Delivery Note")

# Item fields that commonly hold dimensions. The first complete triple wins
# unless Hansatic Settings names the fields.
DIMENSION_CANDIDATES = [
    ("custom_length", "custom_width", "custom_height"),
    ("length", "width", "height"),
    ("item_length", "item_width", "item_height"),
    ("custom_item_length", "custom_item_width", "custom_item_height"),
]
TO_MM = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4, "ft": 304.8}
# Weight UOM names (lowercase) -> kg
TO_KG = {
    "kg": 1.0, "kilogram": 1.0, "kgs": 1.0,
    "gram": 0.001, "g": 0.001, "gm": 0.001, "grams": 0.001,
    "tonne": 1000.0, "ton": 1000.0, "metric ton": 1000.0, "t": 1000.0,
    "pound": 0.45359237, "lb": 0.45359237, "lbs": 0.45359237,
    "ounce": 0.028349523, "oz": 0.028349523,
}


def _fmt(value):
    text = ("%.3f" % value).rstrip("0").rstrip(".")
    return text or "0"


def _settings():
    try:
        return frappe.get_cached_doc("Hansatic Settings")
    except frappe.DoesNotExistError:
        return frappe._dict()


def _origin():
    origin = (_settings().get("hansatic_origin") or DEFAULT_ORIGIN).strip().rstrip("/")
    return origin if re.match(r"^https?://[^/\s]+$", origin) else DEFAULT_ORIGIN


def _dimension_fields():
    meta = frappe.get_meta("Item")
    s = _settings()
    names = [(s.get(k + "_field") or "").strip() for k in ("length", "width", "height")]
    if all(names):
        return tuple(names) if all(meta.has_field(n) for n in names) else None
    for triple in DIMENSION_CANDIDATES:
        if all(meta.has_field(n) for n in triple):
            return triple
    return None


def _doc(doctype, name, ptype):
    if doctype not in DOCTYPES:
        frappe.throw(_("Not supported for {0}").format(doctype), frappe.PermissionError)
    doc = frappe.get_doc(doctype, name)
    doc.check_permission(ptype)
    return doc


@frappe.whitelist()
def get_origin():
    return _origin()


@frappe.whitelist()
def cargo(doctype, name):
    """The document's item lines as CSV text plus a reference, for the pane."""
    doc = _doc(doctype, name, "read")

    merged = {}
    order = []
    for row in doc.get("items") or []:
        if not row.item_code:
            continue
        qty = flt(row.get("stock_qty")) or flt(row.qty) * (flt(row.get("conversion_factor")) or 1.0)
        if qty <= 0:
            continue
        if row.item_code not in merged:
            merged[row.item_code] = [row, 0.0]
            order.append(row.item_code)
        merged[row.item_code][1] += qty

    dims = _dimension_fields()
    unit = (_settings().get("dimension_unit") or "cm").strip().lower()
    mm = TO_MM.get(unit, 10.0)

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    header = ["SKU", "Name", "Qty"]
    if dims:
        header += ["Length mm", "Width mm", "Height mm"]
    header += ["Weight kg"]
    writer.writerow(header)

    item_fields = ["name", "item_name", "weight_per_unit", "weight_uom"] + list(dims or ())
    for code in order:
        row, qty = merged[code]
        item = frappe.db.get_value("Item", code, item_fields, as_dict=True) or frappe._dict()
        line = [code, item.get("item_name") or row.get("item_name") or "", _fmt(qty)]
        if dims:
            values = [flt(item.get(f)) * mm for f in dims]
            line += [_fmt(v) if v > 0 else "" for v in values]
        weight = flt(item.get("weight_per_unit")) * TO_KG.get((item.get("weight_uom") or "kg").strip().lower(), 1.0)
        line += [_fmt(weight) if weight > 0 else ""]
        writer.writerow(line)

    ref = doc.name
    return {
        "csv": out.getvalue() if order else "",
        "sourceRef": ref,
        "fileName": re.sub(r"[^\w.-]+", "_", ref)[:80] + ".csv",
    }


def _summary(p):
    parts = []
    if p.get("vehicle"):
        parts.append(str(p["vehicle"])[:80])
    placed, total = p.get("itemsPlaced"), p.get("itemsTotal")
    if isinstance(placed, (int, float)) and isinstance(total, (int, float)):
        parts.append(_("{0} of {1} items placed").format(cint(placed), cint(total)))
    if isinstance(p.get("fillPct"), (int, float)):
        parts.append(_("{0}% full").format(round(p["fillPct"])))
    if isinstance(p.get("ldm"), (int, float)):
        parts.append("%s LDM" % _fmt(p["ldm"]))
    if isinstance(p.get("weightKg"), (int, float)):
        parts.append("%s kg" % int(round(p["weightKg"])))
    return ", ".join(parts)[:250]


@frappe.whitelist(methods=["POST"])
def save_plan(doctype, name, payload):
    """Stores the plan the user saved in the pane on the document."""
    doc = _doc(doctype, name, "read")
    if not frappe.has_permission(doctype, "write", doc) and not frappe.has_permission(doctype, "submit", doc):
        frappe.throw(_("Not permitted"), frappe.PermissionError)
    payload = frappe.parse_json(payload)
    if not isinstance(payload, dict):
        frappe.throw(_("Invalid load plan."))
    url = str(payload.get("url") or "")
    if not url.startswith(_origin() + "/") or len(url) > 500 or re.search(r"\s", url):
        frappe.throw(_("Invalid load plan link."))
    summary = _summary(payload)
    doc.db_set(
        {
            "hansatic_plan_url": url,
            "hansatic_plan_summary": summary,
            "hansatic_plan_date": now_datetime(),
        },
        update_modified=False,
    )
    doc.add_comment(
        "Comment",
        '{0} <a href="{1}" target="_blank" rel="noopener">{2}</a>'.format(
            frappe.utils.escape_html(_("Load plan saved:")),
            frappe.utils.escape_html(url),
            frappe.utils.escape_html(summary or url),
        ),
    )
    return {"url": url, "summary": summary}
