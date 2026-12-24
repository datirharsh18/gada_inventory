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
	warehouse = filters.get("warehouse") or ""
	values = {
		"item_category": filters.get("item_category") or "",
		"warehouse": warehouse,
	}

	if warehouse:
		rows = frappe.db.sql(
			"""
			SELECT
				i.name AS item,
				i.item_name,
				i.item_category,
				%(warehouse)s AS warehouse,
				i.minimum_stock_level,
				COALESCE(SUM(sb.available_quantity), 0) AS available_quantity
			FROM `tabItem` i
			LEFT JOIN `tabStock Balance` sb
				ON sb.item = i.name AND sb.warehouse = %(warehouse)s
			WHERE i.is_active = 1
				AND i.minimum_stock_level > 0
				AND (%(item_category)s = '' OR i.item_category = %(item_category)s)
			GROUP BY i.name, i.item_name, i.item_category, i.minimum_stock_level
			HAVING available_quantity <= i.minimum_stock_level
			ORDER BY available_quantity ASC, i.item_name ASC
			""",
			values,
			as_dict=True,
		)
	else:
		rows = frappe.db.sql(
			"""
			SELECT
				i.name AS item,
				i.item_name,
				i.item_category,
				'All Warehouses' AS warehouse,
				i.minimum_stock_level,
				COALESCE(SUM(sb.available_quantity), 0) AS available_quantity
			FROM `tabItem` i
			LEFT JOIN `tabStock Balance` sb ON sb.item = i.name
			WHERE i.is_active = 1
				AND i.minimum_stock_level > 0
				AND (%(item_category)s = '' OR i.item_category = %(item_category)s)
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
