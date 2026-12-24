import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class Item(Document):
	def validate(self):
		self.item_code = (self.item_code or "").strip()
		self.item_name = (self.item_name or "").strip()

		if not self.item_code:
			frappe.throw(_("Item Code is required."))

		if not self.item_name:
			frappe.throw(_("Item Name is required."))

		if flt(self.purchase_price) < 0:
			frappe.throw(_("Purchase Price cannot be negative."))

		if flt(self.selling_price) < 0:
			frappe.throw(_("Selling Price cannot be negative."))

		if flt(self.minimum_stock_level) < 0:
			frappe.throw(_("Minimum Stock Level cannot be negative."))
