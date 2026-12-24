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
	conditions = []
	values = {}

	if filters.get("item"):
		conditions.append("sb.item = %(item)s")
		values["item"] = filters["item"]

	if filters.get("item_category"):
		conditions.append("i.item_category = %(item_category)s")
		values["item_category"] = filters["item_category"]

	if filters.get("warehouse"):
		conditions.append("sb.warehouse = %(warehouse)s")
		values["warehouse"] = filters["warehouse"]

	where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

	return frappe.db.sql(
		f"""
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
		{where_clause}
		ORDER BY i.item_name ASC, sb.warehouse ASC
		""",
		values,
		as_dict=True,
	)
