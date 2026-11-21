/* Copyright 2026 Tecnativa - Carlos Dauden
 * License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl). */
import {registry} from "@web/core/registry";

// Wide screens show the pending operations as a table
const TABLE = ".o_stock_barcodes_card_list";
const PRODUCT_ROW = `${TABLE} .o_data_row:has(td[name='product_id']:contains('Tour product'))`;

registry.category("web_tour.tours").add("stock_barcodes_scan", {
    steps: () => [
        {
            content: "Lots shown, empty package column and blank rows hidden",
            trigger: `${TABLE}:has(th[data-name='lot_id']):not(:has(th[data-name='package_id'])) tbody:not(:has(tr:not(.o_data_row)))`,
        },
        {
            content: "Read the product barcode",
            trigger: ".o_stock_barcodes_input",
            run: "edit 1234567890128 && press Enter",
        },
        {
            content: "The product is captured",
            trigger: ".o_stock_barcodes_message.alert-success:contains('Tour product')",
        },
        {
            content: "Show the captured detailed operations",
            trigger:
                ".o_stock_barcodes_form button[name='action_toggle_detailed_operations']:not(.btn-primary)",
            run: "click",
        },
        {
            content: "The barcode input keeps the focus after the button",
            trigger:
                ".o_stock_barcodes_form button[name='action_toggle_detailed_operations'].btn-primary:enabled",
        },
        {
            trigger: ".o_stock_barcodes_input:focus",
        },
        {
            content: "Hide them again",
            trigger:
                ".o_stock_barcodes_form button[name='action_toggle_detailed_operations'].btn-primary",
            run: "click",
        },
        {
            trigger:
                ".o_stock_barcodes_form button[name='action_toggle_detailed_operations']:not(.btn-primary):enabled",
        },
        {
            trigger: ".o_stock_barcodes_input:focus",
        },
        {
            content: "Read the lot product: its only lot in stock is proposed",
            trigger: ".o_stock_barcodes_input",
            run: "edit 2345678901234 && press Enter",
        },
        {
            trigger:
                ".o_stock_barcodes_message.alert-success:contains('Tour lot product')",
        },
        {
            content: "Capture what is left of the first product: 2 units",
            trigger: `${PRODUCT_ROW}:has(td[name='capture_card_quantity']:contains('2.00')) button[name='action_capture_card_remaining']`,
            run: "click",
        },
        {
            trigger: `.o_stock_barcodes_cards:not(:has(${PRODUCT_ROW}))`,
        },
        {
            content: "Validate the transfer",
            trigger: ".o_form_statusbar button[name='action_validate']",
            run: "click",
        },
        {
            content: "Create the backorder",
            trigger: ".modal button[name='process']",
            run: "click",
        },
        {
            content: "Back to the transfers to read",
            trigger: ".o_list_view",
        },
    ],
});
