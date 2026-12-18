# Gada Inventory

A custom inventory management application built on the Frappe Framework v15 for Gada Electronics.

## Features

- Item and warehouse management
- Stock In, Stock Out, and Stock Transfer
- Moving Average inventory valuation
- Negative stock quantity and value prevention
- Stock balances by item and warehouse
- Inventory dashboard and stock reports
- Conservative safeguards for cancellation of older stock movements

## Technology

- Frappe Framework v15
- Python
- MariaDB
- JavaScript

## Valuation

The application maintains a moving average valuation rate. Stock In adds purchase quantity and value. Stock Out and Stock Transfer use the current average valuation rate.

Average valuation rate = Stock Value / Available Quantity.

## Cancellation limitation

The application blocks cancellation of an older stock movement when a later submitted movement touches the same item and warehouse. This is a conservative safeguard, not a full stock-ledger replay or accounting reconciliation system.

## Installation

Requires an existing Frappe v15 bench.

```bash
bench get-app REPOSITORY_URL
bench --site YOUR_SITE_NAME install-app gada_inventory
bench --site YOUR_SITE_NAME migrate
```

## Tests

```bash
bench --site YOUR_SITE_NAME run-tests --app gada_inventory
```

The included tests cover Stock Entry validation. They do not replace integration tests for stock valuation, transfers, concurrent transactions, or cancellation history.

## Main code locations

- `gada_inventory/doctype/stock_entry/`: Stock Entry validation
- `gada_inventory/stock/`: Stock movement, valuation, and cancellation logic
- `gada_inventory/gada_inventory/report/`: Warehouse-wise Script Report
- `gada_inventory/fixtures/`: Custom DocTypes, dashboard, charts, and report configuration

## Permissions

The default Stock Entry permissions are configured for System Manager. Review roles before multi-user production deployment.

## License

MIT
