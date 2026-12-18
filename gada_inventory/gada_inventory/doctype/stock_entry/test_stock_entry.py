import frappe
from frappe.exceptions import ValidationError
from frappe.tests.utils import FrappeTestCase

from gada_inventory.stock.stock_entry import validate_stock_entry


class TestStockEntryValidation(FrappeTestCase):
    def make_entry(self, entry_type, quantity=1, source=None, target=None):
        return frappe._dict({
            "entry_type": entry_type,
            "quantity": quantity,
            "source_warehouse": source,
            "target_warehouse": target,
            "purchase_rate": 500,
            "item": None,
        })

    def test_zero_quantity_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_stock_entry(self.make_entry("Stock In", quantity=0))

    def test_stock_in_requires_target(self):
        with self.assertRaises(ValidationError):
            validate_stock_entry(self.make_entry("Stock In"))

    def test_stock_out_requires_source(self):
        with self.assertRaises(ValidationError):
            validate_stock_entry(self.make_entry("Stock Out"))

    def test_transfer_requires_both_warehouses(self):
        with self.assertRaises(ValidationError):
            validate_stock_entry(self.make_entry("Stock Transfer"))

    def test_transfer_rejects_same_warehouse(self):
        doc = self.make_entry(
            "Stock Transfer",
            source="TEST-WAREHOUSE",
            target="TEST-WAREHOUSE",
        )
        with self.assertRaises(ValidationError):
            validate_stock_entry(doc)

    def test_valid_stock_in_passes(self):
        doc = self.make_entry(
            "Stock In",
            quantity=5,
            target="TEST-WAREHOUSE",
        )
        validate_stock_entry(doc)
