"""Install and remove the demo accounts and the sample records this app created.

Screens are not shipped here. `/digit/login` already draws the account picker when
`digit_login_demo_company` names the site's only company and the demo users exist.
"""

from __future__ import annotations

import json
import os

import frappe
from frappe.installer import update_site_config

MANIFEST = "digit_enterprise_demo.json"
PUBLIC_DEMO_PASSWORD = "2027@Digit"
COMPANY_KEY = "digit_login_demo_company"

SAMPLE = (
	("Customer", {"customer_name": "DIGIT Demo Customer", "customer_type": "Company", "customer_group": "All Customer Groups", "territory": "All Territories"}),
	("Supplier", {"supplier_name": "DIGIT Demo Supplier", "supplier_group": "All Supplier Groups", "supplier_type": "Company"}),
	("Item", {"item_code": "DIGIT-DEMO-ITEM", "item_name": "DIGIT Demo Item", "item_group": "All Item Groups", "stock_uom": "Nos", "is_stock_item": 0}),
	("Lead", {"first_name": "DIGIT", "last_name": "Demo", "lead_name": "DIGIT Demo", "status": "Lead"}),
)


def _manifest_path() -> str:
	return frappe.get_site_path("private", MANIFEST)


def _read() -> dict:
	path = _manifest_path()
	if not os.path.exists(path):
		return {"users": [], "roles": [], "docs": [], "company": None, "company_created": False, "config_set": False}
	with open(path, encoding="utf-8") as handle:
		data = json.load(handle)
	data.setdefault("users", [])
	data.setdefault("roles", [])
	data.setdefault("docs", [])
	return data


def _write(data: dict) -> None:
	path = _manifest_path()
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "w", encoding="utf-8") as handle:
		json.dump(data, handle, indent=1)
		handle.write("\n")


def _password() -> str:
	return os.environ.get("DIGIT_DEMO_PASSWORD") or PUBLIC_DEMO_PASSWORD


def _single_company() -> str | None:
	names = frappe.get_all("Company", pluck="name", limit=2)
	if len(names) == 1:
		return names[0]
	return None


def _insert(doctype: str, fields: dict) -> str | None:
	if not frappe.db.exists("DocType", doctype):
		return None
	try:
		doc = frappe.get_doc({"doctype": doctype, **fields})
		doc.insert(ignore_permissions=True)
		return doc.name
	except Exception:
		frappe.log_error(title=f"digit_enterprise_demo skipped {doctype}")
		return None


def _ensure_role(name: str, made: list[str]) -> None:
	if frappe.db.exists("Role", name):
		return
	role = frappe.get_doc({"doctype": "Role", "role_name": name, "desk_access": 1})
	role.insert(ignore_permissions=True)
	made.append(name)


def _create_d27_users(made_roles: list[str]) -> list[str]:
	"""The six virtual-core personas: same emails and the same role grants."""
	from digit_enterprise.setup import D27_PERSONAS

	password = _password()
	created = []
	for email, _key, first, _group, _en, _ar, grant in D27_PERSONAS:
		for role in grant:
			_ensure_role(role, made_roles)
		if frappe.db.exists("User", email):
			user = frappe.get_doc("User", email)
			have = {row.role for row in user.roles}
			for role in grant:
				if role not in have:
					user.append("roles", {"role": role})
			user.save(ignore_permissions=True)
			continue
		user = frappe.get_doc({
			"doctype": "User",
			"email": email,
			"first_name": first,
			"send_welcome_email": 0,
			"user_type": "System User",
			"roles": [{"role": role} for role in grant],
			"new_password": password,
		})
		user.flags.no_welcome_mail = True
		user.insert(ignore_permissions=True)
		created.append(email)
	return created


def after_install():
	os.environ.setdefault("DIGIT_DEMO_PASSWORD", _password())
	from digit_enterprise.setup import ensure_core_roles

	made_roles = list(ensure_core_roles() or [])
	created_users = _create_d27_users(made_roles)

	company = _single_company()
	company_created = False
	if company is None and frappe.db.count("Company") == 0:
		company = _insert("Company", {
			"company_name": "DIGIT Demo",
			"abbr": "DD",
			"default_currency": "SAR",
			"country": "Saudi Arabia",
		})
		company_created = bool(company)

	config_set = False
	if company and _single_company() == company and not frappe.conf.get(COMPANY_KEY):
		update_site_config(COMPANY_KEY, company)
		frappe.conf[COMPANY_KEY] = company
		config_set = True

	docs: list[list[str]] = []
	lead_fields = dict(SAMPLE[3][1])
	if company:
		lead_fields["company"] = company
	rows = (*SAMPLE[:3], ("Lead", lead_fields))
	for doctype, fields in rows:
		name = _insert(doctype, fields)
		if name:
			docs.append([doctype, name])
	if company and frappe.db.exists("DocType", "Employee"):
		name = _insert("Employee", {
			"first_name": "DIGIT",
			"employee_name": "DIGIT Demo",
			"company": company,
			"status": "Active",
			"gender": "Male",
			"date_of_birth": "1990-01-15",
			"date_of_joining": frappe.utils.add_days(frappe.utils.today(), -30),
		})
		if name:
			docs.append(["Employee", name])

	_store_quick_login(created_users, company)
	_write({
		"users": created_users,
		"roles": made_roles,
		"docs": docs,
		"company": company if company_created else None,
		"company_created": company_created,
		"config_set": config_set,
	})


def _store_quick_login(users: list[str], company: str | None) -> None:
	if not company:
		return
	from digit_enterprise.api.quick_login import store_credential
	from digit_enterprise.setup import D27_PERSONAS

	by_email = {email: key for email, key, *_rest in D27_PERSONAS}
	for email in users:
		key = by_email.get(email, "")
		if not key:
			continue
		try:
			store_credential(key, _password())
		except Exception:
			frappe.log_error(title=f"digit_enterprise_demo quick login skipped {email}")


def before_uninstall():
	data = _read()
	for doctype, name in reversed(data.get("docs") or []):
		if frappe.db.exists(doctype, name):
			frappe.delete_doc(doctype, name, ignore_permissions=True, force=True)
	if data.get("company_created") and data.get("company") and frappe.db.exists("Company", data["company"]):
		try:
			frappe.delete_doc("Company", data["company"], ignore_permissions=True, force=True)
		except Exception:
			frappe.log_error(title="digit_enterprise_demo could not remove the demo company")
	for email in data.get("users") or []:
		if frappe.db.exists("User", email):
			frappe.delete_doc("User", email, ignore_permissions=True, force=True)
	for role in data.get("roles") or []:
		if frappe.db.exists("Role", role) and not frappe.db.exists("Has Role", {"role": role}):
			frappe.delete_doc("Role", role, ignore_permissions=True, force=True)
	if data.get("config_set"):
		_clear_company_config()
	path = _manifest_path()
	if os.path.exists(path):
		os.remove(path)


def _clear_company_config() -> None:
	path = frappe.get_site_path("site_config.json")
	with open(path, encoding="utf-8") as handle:
		config = json.load(handle)
	if COMPANY_KEY not in config:
		return
	config.pop(COMPANY_KEY, None)
	with open(path, "w", encoding="utf-8") as handle:
		json.dump(config, handle, indent=1)
		handle.write("\n")
	if hasattr(frappe.conf, COMPANY_KEY):
		delattr(frappe.conf, COMPANY_KEY)
