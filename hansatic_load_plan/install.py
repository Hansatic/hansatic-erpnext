from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

DOCTYPES = ("Quotation", "Sales Order", "Delivery Note")


def _fields():
    common = {"read_only": 1, "allow_on_submit": 1, "no_copy": 1, "print_hide": 1}
    return [
        {
            "fieldname": "hansatic_section",
            "label": "Load Plan",
            "fieldtype": "Section Break",
            "insert_after": "items",
            "collapsible": 1,
            "collapsible_depends_on": "hansatic_plan_url",
            "print_hide": 1,
        },
        {
            "fieldname": "hansatic_plan_url",
            "label": "Load plan",
            "fieldtype": "Data",
            "options": "URL",
            "insert_after": "hansatic_section",
            **common,
        },
        {
            "fieldname": "hansatic_plan_summary",
            "label": "Load plan summary",
            "fieldtype": "Small Text",
            "insert_after": "hansatic_plan_url",
            **common,
        },
        {
            "fieldname": "hansatic_plan_date",
            "label": "Load plan saved on",
            "fieldtype": "Datetime",
            "insert_after": "hansatic_plan_summary",
            **common,
        },
    ]


def after_install():
    create_custom_fields({dt: _fields() for dt in DOCTYPES}, update=True)
