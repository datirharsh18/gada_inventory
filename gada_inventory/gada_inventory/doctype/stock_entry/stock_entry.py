import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from gada_inventory.gada_inventory.doctype.stock_balance.stock_balance import (
	get_or_create_stock_balance,
	update_stock_balance,
)


class StockEntry(Document):
	def validate(self):
		self.validate_required_fields()
		self.validate_item()
		self.validate_warehouses()
		self.set_default_purchase_rate()
		self.validate_available_stock()

	def validate_required_fields(self):
		if self.entry_type not in ("Stock In", "Stock Out", "Transfer"):
			frappe.throw(_("Entry Type must be Stock In, Stock Out, or Transfer."))

		if not self.entry_date:
			frappe.throw(_("Entry Date is required."))

		if not self.item:
			frappe.throw(_("Item is required."))

		if flt(self.quantity) <= 0:
			frappe.throw(_("Quantity must be greater than zero."))

	def validate_item(self):
		is_active = frappe.db.get_value("Item", self.item, "is_active")
		if is_active is None:
			frappe.throw(_("Item {0} does not exist.").format(self.item))
		if not is_active:
			frappe.throw(_("Item {0} is inactive and cannot be used in a Stock Entry.").format(self.item))

	def validate_warehouses(self):
		if self.entry_type == "Stock In":
			if not self.target_warehouse:
				frappe.throw(_("Target Warehouse is required for Stock In."))
			self.source_warehouse = None
			self.check_warehouse_active(self.target_warehouse)

		elif self.entry_type == "Stock Out":
			if not self.source_warehouse:
				frappe.throw(_("Source Warehouse is required for Stock Out."))
			self.target_warehouse = None
			self.check_warehouse_active(self.source_warehouse)

		elif self.entry_type == "Transfer":
			if not self.source_warehouse or not self.target_warehouse:
				frappe.throw(_("Both Source and Target Warehouses are required for Transfer."))
			if self.source_warehouse == self.target_warehouse:
				frappe.throw(_("Source Warehouse and Target Warehouse must be different."))
			self.check_warehouse_active(self.source_warehouse)
			self.check_warehouse_active(self.target_warehouse)

	def check_warehouse_active(self, warehouse):
		is_active = frappe.db.get_value("Warehouse", warehouse, "is_active")
		if is_active is None:
			frappe.throw(_("Warehouse {0} does not exist.").format(warehouse))
		if not is_active:
			frappe.throw(_("Warehouse {0} is inactive.").format(warehouse))

	def set_default_purchase_rate(self):
		if self.entry_type != "Stock In":
			return

		if self.purchase_rate is None or flt(self.purchase_rate) == 0:
			self.purchase_rate = flt(frappe.db.get_value("Item", self.item, "purchase_price"))

		if flt(self.purchase_rate) < 0:
			frappe.throw(_("Purchase Rate cannot be negative."))

	def validate_available_stock(self):
		if self.entry_type not in ("Stock Out", "Transfer"):
			return

		available = flt(
			frappe.db.get_value(
				"Stock Balance",
				{"item": self.item, "warehouse": self.source_warehouse},
				"available_quantity",
			)
		)
		if flt(self.quantity) > available:
			frappe.throw(
				_("Insufficient stock for Item {0} in Warehouse {1}. Available: {2}, Required: {3}.").format(
					self.item, self.source_warehouse, available, flt(self.quantity)
				)
			)

	def on_submit(self):
		# Prevent duplicate stock updates if on_submit is triggered more than once.
		already_updated = frappe.db.get_value("Stock Entry", self.name, "stock_updated")
		if already_updated:
			frappe.throw(_("Stock has already been updated for Stock Entry {0}.").format(self.name))

		quantity = flt(self.quantity)

		if self.entry_type == "Stock In":
			rate = flt(self.purchase_rate)
			value = quantity * rate
			update_stock_balance(self.item, self.target_warehouse, quantity, value)

		elif self.entry_type == "Stock Out":
			source_balance = get_or_create_stock_balance(self.item, self.source_warehouse)
			rate = flt(source_balance.valuation_rate)
			value = quantity * rate
			update_stock_balance(self.item, self.source_warehouse, -quantity, -value)

		elif self.entry_type == "Transfer":
			source_balance = get_or_create_stock_balance(self.item, self.source_warehouse)
			rate = flt(source_balance.valuation_rate)
			value = quantity * rate
			update_stock_balance(self.item, self.source_warehouse, -quantity, -value)
			update_stock_balance(self.item, self.target_warehouse, quantity, value)

		self.db_set("applied_rate", rate, update_modified=False)
		self.db_set("stock_updated", 1, update_modified=False)

	def before_cancel(self):
		# Check before Frappe changes docstatus to Cancelled so failed cancellations stay Submitted.
		if not frappe.db.get_value("Stock Entry", self.name, "stock_updated"):
			return

		if self.entry_type in ("Stock In", "Transfer"):
			available = flt(
				frappe.db.get_value(
					"Stock Balance",
					{"item": self.item, "warehouse": self.target_warehouse},
					"available_quantity",
				)
			)
			if available < flt(self.quantity) - 0.000001:
				frappe.throw(
					_(
						"Cannot cancel Stock Entry {0}: insufficient stock for Item {1} in Warehouse {2}. Available: {3}, Required to reverse: {4}."
					).format(self.name, self.item, self.target_warehouse, available, flt(self.quantity))
				)

	def on_cancel(self):
		# Only reverse stock if this entry actually updated stock.
		was_updated = frappe.db.get_value("Stock Entry", self.name, "stock_updated")
		if not was_updated:
			return

		quantity = flt(self.quantity)
		value = quantity * flt(self.applied_rate)

		if self.entry_type == "Stock In":
			update_stock_balance(self.item, self.target_warehouse, -quantity, -value)

		elif self.entry_type == "Stock Out":
			update_stock_balance(self.item, self.source_warehouse, quantity, value)

		elif self.entry_type == "Transfer":
			# Reverse target first so cancellation stops cleanly if transferred stock was already used.
			update_stock_balance(self.item, self.target_warehouse, -quantity, -value)
			update_stock_balance(self.item, self.source_warehouse, quantity, value)

		self.db_set("stock_updated", 0, update_modified=False)
