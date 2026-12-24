import frappe
from frappe.exceptions import ValidationError
from frappe.tests import IntegrationTestCase
from frappe.utils import flt, today


class TestStockEntry(IntegrationTestCase):
	def setUp(self):
		self.item = self.make_item("TEST-ITEM-01", "Galaxy Test Phone", purchase_price=1000)
		self.wh_main = self.make_warehouse("TEST-WH-MAIN", "Main Test Warehouse")
		self.wh_shop = self.make_warehouse("TEST-WH-SHOP", "Showroom Test Warehouse")

	def make_item(self, code, name, purchase_price=1000, selling_price=1200, min_stock=5, is_active=1):
		if frappe.db.exists("Item", code):
			return frappe.get_doc("Item", code)

		return frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": name,
				"item_category": "Smartphones",
				"brand": "TestBrand",
				"model_number": "TB-1",
				"purchase_price": purchase_price,
				"selling_price": selling_price,
				"unit_of_measurement": "Nos",
				"minimum_stock_level": min_stock,
				"is_active": is_active,
			}
		).insert(ignore_permissions=True)

	def make_warehouse(self, code, name, warehouse_type="Main Warehouse", is_active=1):
		if frappe.db.exists("Warehouse", code):
			return frappe.get_doc("Warehouse", code)

		return frappe.get_doc(
			{
				"doctype": "Warehouse",
				"warehouse_code": code,
				"warehouse_name": name,
				"location": "Mumbai",
				"warehouse_type": warehouse_type,
				"is_active": is_active,
			}
		).insert(ignore_permissions=True)

	def make_stock_entry(
		self,
		entry_type,
		quantity,
		item=None,
		source_warehouse=None,
		target_warehouse=None,
		purchase_rate=None,
		submit=True,
	):
		entry = frappe.get_doc(
			{
				"doctype": "Stock Entry",
				"entry_type": entry_type,
				"entry_date": today(),
				"item": item or self.item.name,
				"quantity": quantity,
				"source_warehouse": source_warehouse,
				"target_warehouse": target_warehouse,
				"purchase_rate": purchase_rate,
			}
		)
		entry.insert(ignore_permissions=True)
		if submit:
			entry.submit()
		return entry

	def get_balance(self, item, warehouse):
		name = frappe.db.get_value("Stock Balance", {"item": item, "warehouse": warehouse})
		if not name:
			return None
		return frappe.get_doc("Stock Balance", name)

	def test_item_and_warehouse_validations(self):
		with self.assertRaises(ValidationError):
			self.make_item("TEST-NEG-ITEM", "Negative Price Item", purchase_price=-10)

		with self.assertRaises(ValidationError):
			frappe.get_doc(
				{
					"doctype": "Warehouse",
					"warehouse_code": "TEST-BAD-EMAIL",
					"warehouse_name": "Bad Email Warehouse",
					"email_address": "not-an-email",
				}
			).insert(ignore_permissions=True)

	def test_required_field_validations(self):
		with self.assertRaises(ValidationError):
			self.make_stock_entry("Stock In", 0, target_warehouse=self.wh_main.name, submit=False)

		with self.assertRaises(ValidationError):
			self.make_stock_entry("Stock In", 5, submit=False)

		with self.assertRaises(ValidationError):
			self.make_stock_entry("Stock Out", 5, submit=False)

		with self.assertRaises(ValidationError):
			self.make_stock_entry("Transfer", 5, source_warehouse=self.wh_main.name, submit=False)

		with self.assertRaises(ValidationError):
			self.make_stock_entry(
				"Transfer",
				5,
				source_warehouse=self.wh_main.name,
				target_warehouse=self.wh_main.name,
				submit=False,
			)

	def test_stock_in_creates_balance_and_uses_default_rate(self):
		entry = self.make_stock_entry("Stock In", 10, target_warehouse=self.wh_main.name)
		balance = self.get_balance(self.item.name, self.wh_main.name)

		self.assertEqual(flt(entry.purchase_rate), 1000)
		self.assertEqual(flt(balance.available_quantity), 10)
		self.assertEqual(flt(balance.valuation_rate), 1000)
		self.assertEqual(flt(balance.stock_value), 10000)

	def test_weighted_average_valuation_and_single_balance(self):
		self.make_stock_entry("Stock In", 10, target_warehouse=self.wh_main.name, purchase_rate=1000)
		self.make_stock_entry("Stock In", 10, target_warehouse=self.wh_main.name, purchase_rate=2000)

		count = frappe.db.count("Stock Balance", {"item": self.item.name, "warehouse": self.wh_main.name})
		self.assertEqual(count, 1)

		balance = self.get_balance(self.item.name, self.wh_main.name)
		self.assertEqual(flt(balance.available_quantity), 20)
		self.assertEqual(flt(balance.valuation_rate), 1500)
		self.assertEqual(flt(balance.stock_value), 30000)

	def test_stock_out_and_negative_stock_prevention(self):
		self.make_stock_entry("Stock In", 10, target_warehouse=self.wh_main.name, purchase_rate=1000)
		self.make_stock_entry("Stock Out", 4, source_warehouse=self.wh_main.name)

		balance = self.get_balance(self.item.name, self.wh_main.name)
		self.assertEqual(flt(balance.available_quantity), 6)
		self.assertEqual(flt(balance.stock_value), 6000)

		with self.assertRaises(ValidationError):
			self.make_stock_entry("Stock Out", 7, source_warehouse=self.wh_main.name)

	def test_transfer_moves_quantity_and_preserves_total_value(self):
		self.make_stock_entry("Stock In", 10, target_warehouse=self.wh_main.name, purchase_rate=1200)
		self.make_stock_entry(
			"Transfer",
			3,
			source_warehouse=self.wh_main.name,
			target_warehouse=self.wh_shop.name,
		)

		source = self.get_balance(self.item.name, self.wh_main.name)
		target = self.get_balance(self.item.name, self.wh_shop.name)

		self.assertEqual(flt(source.available_quantity), 7)
		self.assertEqual(flt(source.stock_value), 8400)
		self.assertEqual(flt(target.available_quantity), 3)
		self.assertEqual(flt(target.stock_value), 3600)

	def test_cancellation_reverses_stock_and_blocks_negative(self):
		stock_in = self.make_stock_entry(
			"Stock In", 10, target_warehouse=self.wh_main.name, purchase_rate=1000
		)
		stock_out = self.make_stock_entry("Stock Out", 4, source_warehouse=self.wh_main.name)

		# Cannot cancel the Stock In while 4 units are already issued out.
		with self.assertRaises(ValidationError):
			stock_in.cancel()

		stock_out.reload()
		stock_out.cancel()
		self.assertEqual(flt(self.get_balance(self.item.name, self.wh_main.name).available_quantity), 10)

		stock_in.reload()
		stock_in.cancel()
		balance = self.get_balance(self.item.name, self.wh_main.name)
		self.assertEqual(flt(balance.available_quantity), 0)
		self.assertEqual(flt(balance.stock_value), 0)

	def test_duplicate_submit_update_is_prevented(self):
		entry = self.make_stock_entry("Stock In", 5, target_warehouse=self.wh_main.name, purchase_rate=500)
		with self.assertRaises(ValidationError):
			entry.on_submit()

		# Calling on_cancel a second time should be a safe no-op.
		entry.cancel()
		entry.on_cancel()
		self.assertEqual(flt(self.get_balance(self.item.name, self.wh_main.name).available_quantity), 0)
