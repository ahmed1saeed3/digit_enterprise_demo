"""The demo app declares its dependencies and removes only its own install set."""

import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "hooks.py"
INSTALL = ROOT / "install.py"


def _assign(path: Path, name: str):
	tree = ast.parse(path.read_text(encoding="utf-8"))
	for node in tree.body:
		if isinstance(node, ast.Assign):
			for target in node.targets:
				if isinstance(target, ast.Name) and target.id == name:
					return ast.literal_eval(node.value)
	raise AssertionError(f"{name} missing")


class TestApp(unittest.TestCase):
	def test_requires_digit_enterprise_and_ships_no_pages(self):
		self.assertEqual(_assign(HOOKS, "required_apps"), ["frappe", "erpnext", "digit_enterprise"])
		self.assertIn("digit_enterprise_demo.install.after_install", _assign(HOOKS, "after_install"))
		self.assertIn("digit_enterprise_demo.install.before_uninstall", _assign(HOOKS, "before_uninstall"))
		www = ROOT / "www"
		self.assertFalse(www.exists())

	def test_uninstall_clears_only_the_manifest(self):
		text = INSTALL.read_text(encoding="utf-8")
		self.assertIn("data.get(\"users\")", text)
		self.assertIn("data.get(\"docs\")", text)
		self.assertIn("data.get(\"config_set\")", text)
		self.assertNotIn("frappe.db.delete(\"User\"", text)


if __name__ == "__main__":
	unittest.main()
