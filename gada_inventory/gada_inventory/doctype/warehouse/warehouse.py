import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import validate_email_address


class Warehouse(Document):
	def validate(self):
		self.warehouse_code = (self.warehouse_code or "").strip()
		self.warehouse_name = (self.warehouse_name or "").strip()

		if not self.warehouse_code:
			frappe.throw(_("Warehouse Code is required."))

		if not self.warehouse_name:
			frappe.throw(_("Warehouse Name is required."))

		if self.email_address:
			validate_email_address(self.email_address, throw=True)
