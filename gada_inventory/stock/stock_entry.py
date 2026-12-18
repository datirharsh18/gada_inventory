import frappe
from frappe.utils import flt, now_datetime


def validate_stock_entry(doc, method=None):
    if not doc.quantity or flt(doc.quantity) <= 0:
        frappe.throw("Quantity must be greater than zero.")

    if doc.entry_type == "Stock In" and not doc.target_warehouse:
        frappe.throw("Please select a target warehouse.")

    if doc.entry_type == "Stock Out" and not doc.source_warehouse:
        frappe.throw("Please select a source warehouse.")

    if doc.entry_type == "Stock Transfer":
        if not doc.source_warehouse or not doc.target_warehouse:
            frappe.throw("Please select both source and target warehouses.")

        if doc.source_warehouse == doc.target_warehouse:
            frappe.throw("Source and target warehouses must be different.")

    if doc.entry_type == "Stock In" and not flt(doc.purchase_rate) and doc.item:
        doc.purchase_rate = (
            frappe.db.get_value("Item", doc.item, "purchase_price") or 0
        )


def get_stock_balance(item, warehouse):
    balance_name = frappe.db.sql(
        """
        SELECT name FROM `tabStock Balance`
        WHERE item = %s AND warehouse = %s
        FOR UPDATE
        """,
        (item, warehouse),
    )
    if balance_name:
        return frappe.get_doc("Stock Balance", balance_name[0][0])

    balance = frappe.get_doc({
        "doctype": "Stock Balance",
        "item": item,
        "warehouse": warehouse,
        "available_quantity": 0,
        "reserved_quantity": 0,
        "valuation_rate": 0,
        "stock_value": 0,
    })
    balance.insert(ignore_permissions=True)
    return balance


def update_stock_balance(item, warehouse, quantity_change, value_change):
    balance = get_stock_balance(item, warehouse)
    new_quantity = flt(balance.available_quantity) + flt(quantity_change)
    new_value = flt(balance.stock_value) + flt(value_change)

    if new_quantity < -0.000001:
        frappe.throw(f"Insufficient stock for item {item} in warehouse {warehouse}.")
    if new_value < -0.01:
        frappe.throw(f"Stock value cannot become negative for item {item} in warehouse {warehouse}.")

    if abs(new_quantity) < 0.000001:
        new_quantity = 0
    if abs(new_value) < 0.01:
        new_value = 0

    balance.available_quantity = new_quantity
    balance.stock_value = new_value
    balance.valuation_rate = new_value / new_quantity if new_quantity > 0 else 0
    balance.last_updated = now_datetime()
    balance.save(ignore_permissions=True)
    return balance


def on_submit_stock_entry(doc, method=None):
    quantity = flt(doc.quantity)

    if doc.entry_type == "Stock In":
        rate = flt(doc.purchase_rate)
        value = quantity * rate
        doc.db_set("valuation_rate", rate, update_modified=False)
        update_stock_balance(doc.item, doc.target_warehouse, quantity, value)

    elif doc.entry_type == "Stock Out":
        balance = get_stock_balance(doc.item, doc.source_warehouse)
        rate = flt(balance.valuation_rate)
        value = quantity * rate
        doc.db_set("valuation_rate", rate, update_modified=False)
        update_stock_balance(doc.item, doc.source_warehouse, -quantity, -value)

    elif doc.entry_type == "Stock Transfer":
        source = get_stock_balance(doc.item, doc.source_warehouse)
        rate = flt(source.valuation_rate)
        value = quantity * rate
        doc.db_set("valuation_rate", rate, update_modified=False)
        update_stock_balance(doc.item, doc.source_warehouse, -quantity, -value)
        update_stock_balance(doc.item, doc.target_warehouse, quantity, value)


def prevent_cancellation_after_later_movements(doc):
    affected = set()
    if doc.entry_type == "Stock In":
        affected.add(doc.target_warehouse)
    elif doc.entry_type == "Stock Out":
        affected.add(doc.source_warehouse)
    elif doc.entry_type == "Stock Transfer":
        affected.update([doc.source_warehouse, doc.target_warehouse])
    affected.discard(None)

    if not affected or not doc.creation:
        return

    later_entries = frappe.get_all(
        "Stock Entry",
        filters={
            "item": doc.item,
            "docstatus": 1,
            "creation": [">", doc.creation],
            "name": ["!=", doc.name],
        },
        fields=["name", "entry_type", "source_warehouse", "target_warehouse"],
    )

    for entry in later_entries:
        touched = set()
        if entry.entry_type == "Stock In":
            touched.add(entry.target_warehouse)
        elif entry.entry_type == "Stock Out":
            touched.add(entry.source_warehouse)
        elif entry.entry_type == "Stock Transfer":
            touched.update([entry.source_warehouse, entry.target_warehouse])

        if affected.intersection(touched):
            frappe.throw(
                "Cannot cancel this older Stock Entry because later movement "
                f"{entry.name} affects the same item and warehouse. Cancel later "
                "movements first. This safeguard is conservative."
            )


def on_cancel_stock_entry(doc, method=None):
    prevent_cancellation_after_later_movements(doc)
    quantity = flt(doc.quantity)
    value = quantity * flt(doc.valuation_rate)

    if doc.entry_type == "Stock In":
        update_stock_balance(doc.item, doc.target_warehouse, -quantity, -value)
    elif doc.entry_type == "Stock Out":
        update_stock_balance(doc.item, doc.source_warehouse, quantity, value)
    elif doc.entry_type == "Stock Transfer":
        update_stock_balance(doc.item, doc.source_warehouse, quantity, value)
        update_stock_balance(doc.item, doc.target_warehouse, -quantity, -value)


def ensure_stock_balance_unique_index():
    indexes = frappe.db.sql(
        """
        SHOW INDEX FROM `tabStock Balance`
        WHERE Key_name = 'unique_item_warehouse'
        """,
        as_dict=True,
    )
    if not indexes:
        frappe.db.add_unique(
            "Stock Balance", ["item", "warehouse"], "unique_item_warehouse"
        )
