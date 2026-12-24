frappe.ui.form.on("Stock Entry", {
	entry_type(frm) {
		if (frm.doc.entry_type === "Stock In") {
			frm.set_value("source_warehouse", "");
		} else if (frm.doc.entry_type === "Stock Out") {
			frm.set_value("target_warehouse", "");
		}
	},

	item(frm) {
		if (frm.doc.entry_type === "Stock In" && frm.doc.item) {
			frappe.db.get_value("Item", frm.doc.item, "purchase_price", (r) => {
				if (r && r.purchase_price !== undefined) {
					frm.set_value("purchase_rate", r.purchase_price);
				}
			});
		}
	},
});
