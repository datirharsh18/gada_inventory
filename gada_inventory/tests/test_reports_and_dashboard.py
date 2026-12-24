import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import flt, today

from gada_inventory.gada_inventory.report.item_wise_stock_report.item_wise_stock_report import (
	execute as run_item_wise_report,
)
from gada_inventory.gada_inventory.report.low_stock_report.low_stock_report import (
	execute as run_low_stock_report,
)
from gada_inventory.gada_inventory.report.stock_summary_by_warehouse.stock_summary_by_warehouse import (
	execute as run_warehouse_summary,
)


class TestReportsAndDashboard(IntegrationTestCase):
	def setUp(self):
		self.wh_a = self.make_warehouse("RPT-WH-A", "Report Warehouse A")
		self.wh_b = self.make_warehouse("RPT-WH-B", "Report Warehouse B")
		self.item_low = self.make_item("RPT-ITEM-LOW", "Low Stock TV", "Televisions", min_stock=10)
		self.item_out = self.make_item("RPT-ITEM-OUT", "Out of Stock Earbuds", "Audio", min_stock=5)

		self.submit_stock_in(self.item_low.name, self.wh_a.name, 4, 25000)
		self.submit_stock_in(self.item_low.name, self.wh_b.name, 2, 25000)

	def make_warehouse(self, code, name):
		if frappe.db.exists("Warehouse", code):
			return frappe.get_doc("Warehouse", code)
		return frappe.get_doc(
			{
				"doctype": "Warehouse",
				"warehouse_code": code,
				"warehouse_name": name,
				"warehouse_type": "Main Warehouse",
				"is_active": 1,
			}
		).insert(ignore_permissions=True)

	def make_item(self, code, name, category, min_stock=5):
		if frappe.db.exists("Item", code):
			return frappe.get_doc("Item", code)
		return frappe.get_doc(
			{
				"doctype": "Item",
				"item_code": code,
				"item_name": name,
				"item_category": category,
				"purchase_price": 1000,
				"selling_price": 1500,
				"unit_of_measurement": "Nos",
				"minimum_stock_level": min_stock,
				"is_active": 1,
			}
		).insert(ignore_permissions=True)

	def submit_stock_in(self, item, warehouse, qty, rate):
		return (
			frappe.get_doc(
				{
					"doctype": "Stock Entry",
					"entry_type": "Stock In",
					"entry_date": today(),
					"item": item,
					"target_warehouse": warehouse,
					"quantity": qty,
					"purchase_rate": rate,
				}
			)
			.insert(ignore_permissions=True)
			.submit()
		)

	def test_stock_summary_by_warehouse_report(self):
		_cols, rows, _msg, chart = run_warehouse_summary({"warehouse": self.wh_a.name})
		self.assertEqual(len(rows), 1)
		self.assertEqual(rows[0].warehouse, self.wh_a.name)
		self.assertEqual(flt(rows[0].total_quantity), 4)
		self.assertEqual(flt(rows[0].total_stock_value), 100000)
		self.assertIsNotNone(chart)

	def test_item_wise_stock_report(self):
		_cols, rows = run_item_wise_report({"item": self.item_low.name})
		self.assertEqual(len(rows), 2)
		self.assertEqual(sum(flt(r.available_quantity) for r in rows), 6)

	def test_low_stock_report(self):
		_cols, rows = run_low_stock_report()
		by_item = {row.item: row for row in rows}

		self.assertIn(self.item_low.name, by_item)
		self.assertEqual(flt(by_item[self.item_low.name].available_quantity), 6)
		self.assertEqual(flt(by_item[self.item_low.name].shortage), 4)
		self.assertEqual(by_item[self.item_low.name].status, "Low Stock")

		self.assertIn(self.item_out.name, by_item)
		self.assertEqual(flt(by_item[self.item_out.name].available_quantity), 0)
		self.assertEqual(by_item[self.item_out.name].status, "Out of Stock")

	def test_dashboard_cards_and_charts_exist(self):
		dashboard = frappe.get_doc("Dashboard", "Inventory Management Dashboard")
		card_names = [row.card for row in dashboard.cards]
		chart_names = [row.chart for row in dashboard.charts]

		self.assertEqual(
			card_names,
			["Total Items", "Total Warehouses", "Total Stock Quantity", "Total Stock Value"],
		)
		self.assertEqual(chart_names, ["Stock by Warehouse", "Items by Category"])
