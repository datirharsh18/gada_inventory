import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	columns = get_columns()
	data = get_data(filters)
	return columns, data


def get_columns():
	return [
		{
			"label": _("Item Code"),
			"fieldname": "item",
			"fieldtype": "Link",
			"options": "Item",
			"width": 150,
		},
		{
			"label": _("Item Name"),
			"fieldname": "item_name",
			"fieldtype": "Data",
			"width": 200,
		},
		{
			"label": _("Item Category"),
			"fieldname": "item_category",
			"fieldtype": "Data",
			"width": 140,
		},
		{
			"label": _("Warehouse"),
			"fieldname": "warehouse",
			"fieldtype": "Link",
			"options": "Warehouse",
			"width": 150,
		},
		{
			"label": _("Available Quantity"),
			"fieldname": "available_quantity",
			"fieldtype": "Float",
			"width": 140,
		},
		{
			"label": _("Valuation Rate"),
			"fieldname": "valuation_rate",
			"fieldtype": "Currency",
			"width": 130,
		},
		{
			"label": _("Stock Value"),
			"fieldname": "stock_value",
			"fieldtype": "Currency",
			"width": 140,
		},
		{
			"label": _("Last Updated"),
			"fieldname": "last_updated",
			"fieldtype": "Datetime",
			"width": 170,
		},
	]


def get_data(filters):
	values = {
		"item": filters.get("item") or "",
		"item_category": filters.get("item_category") or "",
		"warehouse": filters.get("warehouse") or "",
	}

	return frappe.db.sql(
		"""
		SELECT
			sb.item,
			i.item_name,
			i.item_category,
			sb.warehouse,
			sb.available_quantity,
			sb.valuation_rate,
			sb.stock_value,
			sb.last_updated
		FROM `tabStock Balance` sb
		INNER JOIN `tabItem` i ON i.name = sb.item
		WHERE (%(item)s = '' OR sb.item = %(item)s)
			AND (%(item_category)s = '' OR i.item_category = %(item_category)s)
			AND (%(warehouse)s = '' OR sb.warehouse = %(warehouse)s)
		ORDER BY i.item_name ASC, sb.warehouse ASC
		""",
		values,
		as_dict=True,
	)
