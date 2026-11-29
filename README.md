# DIGIT Enterprise Demo

A Frappe app with no screens. It requires `frappe`, `erpnext`, and `digit_enterprise`.

When it is installed it creates the seven DIGIT demo users, any of the seven DIGIT roles that are missing, and a few sample Customer, Supplier, Item, Lead, and Employee records. It points the existing `/digit/login` page (shipped by `digit_enterprise`) at the site's single company so that page shows the demo account picker. Removing the app deletes only the users, roles, and records this app created, and clears that company setting when this app wrote it.

Every screen is still `digit_enterprise`. Updating `digit_enterprise` updates this site without a change here.
