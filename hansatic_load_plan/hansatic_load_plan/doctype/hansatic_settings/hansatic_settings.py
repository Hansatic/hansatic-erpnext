import re

import frappe
from frappe import _
from frappe.model.document import Document


class HansaticSettings(Document):
    def validate(self):
        meta = frappe.get_meta("Item")
        names = [self.length_field, self.width_field, self.height_field]
        if any(names) and not all(names):
            frappe.throw(_("Set all three dimension fields, or none to detect them automatically."))
        for n in filter(None, names):
            if not meta.has_field(n):
                frappe.throw(_("Item has no field named {0}").format(n))
        if self.hansatic_origin and not re.match(r"^https?://[^/\s]+$", self.hansatic_origin.strip().rstrip("/")):
            frappe.throw(_("Hansatic address must look like https://hansatic.com"))
