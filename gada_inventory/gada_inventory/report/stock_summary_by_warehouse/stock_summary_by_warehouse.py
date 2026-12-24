import frappe
from frappe import _


def execute(filters=None):
	filters = filters or {}
	columns = get_columns()
	data = get_data(filters)
	chart = get_chart(data)
	return columns, data, None, chart


def get_columns():
	return [
		{
			"label": _("Warehouse"),
			"fieldname": "warehouse",
			"fieldtype": "Link",
			"options": "Warehouse",
			"width": 160,
		},
		{
			"label": _("Warehouse Name"),
			"fieldname": "warehouse_name",
			"fieldtype": "Data",
			"width": 200,
		},
		{
			"label": _("Warehouse Type"),
			"fieldname": "warehouse_type",
			"fieldtype": "Data",
			"width": 150,
		},
		{
			"label": _("Total Items"),
			"fieldname": "total_items",
			"fieldtype": "Int",
			"width": 120,
		},
		{
			"label": _("Total Quantity"),
			"fieldname": "total_quantity",
			"fieldtype": "Float",
			"width": 140,
		},
		{
			"label": _("Total Stock Value"),
			"fieldname": "total_stock_value",
			"fieldtype": "Currency",
			"width": 160,
		},
	]


def get_data(filters):
	conditions = []
	values = {}

	if filters.get("warehouse"):
		conditions.append("w.name = %(warehouse)s")
		values["warehouse"] = filters["warehouse"]

	where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

	return frappe.db.sql(
		f"""
		SELECT
			w.name AS warehouse,
			w.warehouse_name,
			w.warehouse_type,
			COUNT(CASE WHEN sb.available_quantity > 0 THEN sb.item END) AS total_items,
			COALESCE(SUM(sb.available_quantity), 0) AS total_quantity,
			COALESCE(SUM(sb.stock_value), 0) AS total_stock_value
		FROM `tabWarehouse` w
		LEFT JOIN `tabStock Balance` sb ON sb.warehouse = w.name
		{where_clause}
		GROUP BY w.name, w.warehouse_name, w.warehouse_type
		ORDER BY total_stock_value DESC, w.name ASC
		""",
		values,
		as_dict=True,
	)


def get_chart(data):
	if not data:
		return None

	return {
		"data": {
			"labels": [row.warehouse_name or row.warehouse for row in data],
			"datasets": [
				{
					"name": _("Total Quantity"),
					"values": [row.total_quantity for row in data],
				}
			],
		},
		"type": "bar",
	}
