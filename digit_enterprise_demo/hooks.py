app_name = "digit_enterprise_demo"
app_title = "DIGIT Enterprise Demo"
app_publisher = "Digit"
app_description = "Demo users and sample records for DIGIT Enterprise. Screens stay in digit_enterprise."
app_email = "dev@example.com"
app_license = "mit"
app_version = "1.0.6"

required_apps = ["frappe", "erpnext", "digit_enterprise"]

# Users carry passwords and sample records point at the site's company, so they are created
# in after_install rather than as static fixtures. Uninstall deletes only that set.
after_install = ["digit_enterprise_demo.install.after_install"]
before_uninstall = ["digit_enterprise_demo.install.before_uninstall"]
