frappe.query_reports["Low Stock Report"] = {
	filters: [
		{
			fieldname: "item_category",
			label: __("Item Category"),
			fieldtype: "Select",
			options:
				"\nSmartphones\nLaptops\nTelevisions\nHome Appliances\nAudio\nAccessories\nOther",
		},
		{
			fieldname: "warehouse",
			label: __("Warehouse"),
			fieldtype: "Link",
			options: "Warehouse",
		},
	],
};
