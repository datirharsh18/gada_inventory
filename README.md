# Gada Inventory

Simple Electronics Inventory Management System built from scratch on the **Frappe Framework `develop` branch** (`17.0.0-dev`).

## Main DocTypes

1. **Item** — Product master (`item_code`, `item_name`, `item_category`, `brand`, `model_number`, pricing, UOM, `minimum_stock_level`, `is_active`).
2. **Warehouse** — Storage locations and showrooms (`warehouse_code`, `warehouse_name`, `location`, `warehouse_type`, manager, contact info, `is_active`).
3. **Stock Entry** — Submittable transactions supporting `Stock In`, `Stock Out`, and `Transfer` with:
   - Required field validation
   - Automatic `Stock Balance` updates (weighted-average valuation)
   - Negative stock prevention (on save and with row lock on submit)
   - Safe cancellation reversal
   - Duplicate stock update prevention (`stock_updated` guard)
4. **Stock Balance** — One balance record per `(item, warehouse)` combination, tracking `available_quantity`, `valuation_rate`, `stock_value`, and `last_updated`.

## Reports

- **Stock Summary by Warehouse**
- **Item-wise Stock Report**
- **Low Stock Report**

## Dashboard

**Inventory Management Dashboard**:
- Number Cards: `Total Items`, `Total Warehouses`, `Total Stock Quantity`, `Total Stock Value`
- Charts: `Stock by Warehouse`, `Items by Category`

## Running Tests

```bash
bench --site gada-inventory.localhost run-tests --app gada_inventory
```
