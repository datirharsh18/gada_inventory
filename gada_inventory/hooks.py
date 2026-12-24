app_name = "gada_inventory"
app_title = "Gada Inventory"
app_publisher = "Gada Electronics"
app_description = "Simple Electronics Inventory Management System built on Frappe Framework develop."
app_email = "harsh.d@frappe.io"
app_license = "mit"

# Ensure (item, warehouse) uniqueness on Stock Balance at the database level.
after_migrate = [
	"gada_inventory.gada_inventory.doctype.stock_balance.stock_balance.ensure_unique_item_warehouse_index"
]
