import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, now_datetime


class StockBalance(Document):
	def validate(self):
		if not self.item or not self.warehouse:
			frappe.throw(_("Item and Warehouse are required for Stock Balance."))

		duplicate = frappe.db.exists(
			"Stock Balance",
			{
				"item": self.item,
				"warehouse": self.warehouse,
				"name": ["!=", self.name],
			},
		)
		if duplicate:
			frappe.throw(
				_("A Stock Balance already exists for Item {0} in Warehouse {1}.").format(
					self.item, self.warehouse
				)
			)

		if flt(self.available_quantity) < 0:
			frappe.throw(_("Available Quantity cannot be negative."))

		if flt(self.stock_value) < 0:
			frappe.throw(_("Stock Value cannot be negative."))

		self.last_updated = now_datetime()


def get_or_create_stock_balance(item, warehouse):
	"""Fetch the Stock Balance row with a row lock, or create a zeroed one."""
	rows = frappe.db.sql(
		"""
		SELECT name
		FROM `tabStock Balance`
		WHERE item = %s AND warehouse = %s
		FOR UPDATE
		""",
		(item, warehouse),
	)
	if rows:
		return frappe.get_doc("Stock Balance", rows[0][0])

	balance = frappe.get_doc(
		{
			"doctype": "Stock Balance",
			"item": item,
			"warehouse": warehouse,
			"available_quantity": 0,
			"valuation_rate": 0,
			"stock_value": 0,
			"last_updated": now_datetime(),
		}
	)
	balance.insert(ignore_permissions=True)
	return balance


def update_stock_balance(item, warehouse, quantity_change, value_change):
	"""Apply a quantity and value delta to an item's balance in a warehouse."""
	balance = get_or_create_stock_balance(item, warehouse)

	new_quantity = flt(balance.available_quantity) + flt(quantity_change)
	new_value = flt(balance.stock_value) + flt(value_change)

	if new_quantity < -0.000001:
		frappe.throw(
			_("Insufficient stock for Item {0} in Warehouse {1}. Available: {2}, Requested change: {3}.").format(
				item, warehouse, flt(balance.available_quantity), flt(quantity_change)
			)
		)

	if abs(new_quantity) < 0.000001:
		new_quantity = 0
		new_value = 0
	elif new_value < 0:
		# Protect against tiny rounding leftovers during reversals.
		if abs(new_value) < 0.01:
			new_value = 0
		else:
			frappe.throw(
				_("Stock Value cannot become negative for Item {0} in Warehouse {1}.").format(
					item, warehouse
				)
			)

	balance.available_quantity = new_quantity
	balance.stock_value = new_value
	balance.valuation_rate = new_value / new_quantity if new_quantity > 0 else 0
	balance.last_updated = now_datetime()
	balance.save(ignore_permissions=True)
	return balance


def ensure_unique_item_warehouse_index():
	"""Guarantee one Stock Balance row per (item, warehouse) in MariaDB."""
	if not frappe.db.table_exists("Stock Balance"):
		return

	existing = frappe.db.sql(
		"""
		SHOW INDEX FROM `tabStock Balance`
		WHERE Key_name = 'unique_item_warehouse'
		""",
		as_dict=True,
	)
	if not existing:
		frappe.db.add_unique("Stock Balance", ["item", "warehouse"], "unique_item_warehouse")
