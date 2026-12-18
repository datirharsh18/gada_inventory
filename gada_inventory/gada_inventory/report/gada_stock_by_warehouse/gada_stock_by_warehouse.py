import frappe


def execute(filters=None):
    columns = [
        {
            "label": "Warehouse",
            "fieldname": "warehouse_name",
            "fieldtype": "Data",
            "width": 250
        },
        {
            "label": "Available Quantity",
            "fieldname": "available_quantity",
            "fieldtype": "Float",
            "width": 180
        }
    ]

    data = frappe.db.sql("""
        SELECT
            COALESCE(w.warehouse_name, sb.warehouse) AS warehouse_name,
            SUM(sb.available_quantity) AS available_quantity
        FROM `tabStock Balance` sb
        LEFT JOIN `tabWarehouse` w
            ON w.name = sb.warehouse
        GROUP BY sb.warehouse, w.warehouse_name
        ORDER BY warehouse_name
    """, as_dict=True)

    return columns, data
