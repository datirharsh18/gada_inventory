import frappe
from frappe.exceptions import ValidationError
from frappe.tests import IntegrationTestCase
from frappe.utils import today


class TestStockEntryValidation(IntegrationTestCase):
	def make_entry(self, entry_type, quantity=1, source=None, target=None):
		return frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"entry_type": entry_type,
				"entry_date": today(),
				"quantity": quantity,
				"source_warehouse": source,
				"target_warehouse": target,
				"purchase_rate": 500,
			}
		)

	def test_zero_quantity_is_rejected(self):
		doc = self.make_entry("Stock In", quantity=0)
		with self.assertRaises(ValidationError):
			doc.validate_required_fields()

	def test_stock_in_requires_target(self):
		doc = self.make_entry("Stock In")
		with self.assertRaises(ValidationError):
			doc.validate_warehouses()

	def test_stock_out_requires_source(self):
		doc = self.make_entry("Stock Out")
		with self.assertRaises(ValidationError):
			doc.validate_warehouses()

	def test_transfer_requires_both_warehouses(self):
		doc = self.make_entry("Transfer")
		with self.assertRaises(ValidationError):
			doc.validate_warehouses()

	def test_transfer_rejects_same_warehouse(self):
		doc = self.make_entry(
			"Transfer",
			source="TEST-WAREHOUSE",
			target="TEST-WAREHOUSE",
		)
		with self.assertRaises(ValidationError):
			doc.validate_warehouses()
