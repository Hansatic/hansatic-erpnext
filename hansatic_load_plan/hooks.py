app_name = "hansatic_load_plan"
app_title = "Hansatic Load Planner"
app_publisher = "Hansatic"
app_description = "Plan truck and container loads from ERPNext orders"
app_email = "contact@hansatic.com"
app_license = "Proprietary"
app_logo_url = "/assets/hansatic_load_plan/images/logo.png"

required_apps = ["erpnext"]

doctype_js = {
    "Quotation": "public/js/load_plan.js",
    "Sales Order": "public/js/load_plan.js",
    "Delivery Note": "public/js/load_plan.js",
}

after_install = "hansatic_load_plan.install.after_install"
after_migrate = "hansatic_load_plan.install.after_install"
