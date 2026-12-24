import frappe
from frappe import _
from frappe.utils import flt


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
			"fieldtype": "Data",
			"width": 150,
		},
		{
			"label": _("Minimum Stock Level"),
			"fieldname": "minimum_stock_level",
			"fieldtype": "Float",
			"width": 160,
		},
		{
			"label": _("Available Quantity"),
			"fieldname": "available_quantity",
			"fieldtype": "Float",
			"width": 140,
		},
		{
			"label": _("Shortage"),
			"fieldname": "shortage",
			"fieldtype": "Float",
			"width": 120,
		},
		{
			"label": _("Status"),
			"fieldname": "status",
			"fieldtype": "Data",
			"width": 120,
		},
	]


def get_data(filters):
	conditions = ["i.is_active = 1", "i.minimum_stock_level > 0"]
	values = {}

	if filters.get("item_category"):
		conditions.append("i.item_category = %(item_category)s")
		values["item_category"] = filters["item_category"]

	warehouse = filters.get("warehouse")
	if warehouse:
		values["warehouse"] = warehouse
		join_sql = "LEFT JOIN `tabStock Balance` sb ON sb.item = i.name AND sb.warehouse = %(warehouse)s"
		warehouse_select = "%(warehouse)s AS warehouse"
	else:
		join_sql = "LEFT JOIN `tabStock Balance` sb ON sb.item = i.name"
		warehouse_select = "'All Warehouses' AS warehouse"

	where_clause = " AND ".join(conditions)

	rows = frappe.db.sql(
		f"""
		SELECT
			i.name AS item,
			i.item_name,
			i.item_category,
			{warehouse_select},
			i.minimum_stock_level,
			COALESCE(SUM(sb.available_quantity), 0) AS available_quantity
		FROM `tabItem` i
		{join_sql}
		WHERE {where_clause}
		GROUP BY i.name, i.item_name, i.item_category, i.minimum_stock_level
		HAVING available_quantity <= i.minimum_stock_level
		ORDER BY available_quantity ASC, i.item_name ASC
		""",
		values,
		as_dict=True,
	)

	for row in rows:
		available = flt(row.available_quantity)
		minimum = flt(row.minimum_stock_level)
		row.shortage = max(minimum - available, 0)
		row.status = _("Out of Stock") if available <= 0 else _("Low Stock")

	return rows
