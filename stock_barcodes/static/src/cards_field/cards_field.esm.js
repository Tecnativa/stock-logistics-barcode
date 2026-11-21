/* Copyright 2026 Tecnativa - Carlos Dauden
 * License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl). */
import {X2ManyField, x2ManyField} from "@web/views/fields/x2many/x2many_field";
import {ListRenderer} from "@web/views/list/list_renderer";
import {registry} from "@web/core/registry";

function isEmpty(value) {
    if (value && typeof value === "object" && "count" in value) {
        // Many2many tags
        return !value.count;
    }
    return !value;
}

/**
 * Table of the cards of the barcode screen: no blank rows below the cards,
 * and the columns with ``options="{'hide_if_empty': True}"`` are hidden when
 * no card has a value in them (e.g. the lots of products without tracking).
 * With a field name as option, the column hides when that field is empty on
 * every card (e.g. the secondary quantities without a secondary unit).
 */
export class StockBarcodesCardsListRenderer extends ListRenderer {
    get getEmptyRowIds() {
        return [];
    }

    getActiveColumns() {
        const records = this.props.list.records;
        return super.getActiveColumns().filter((column) => {
            const hideIfEmpty = column.options?.hide_if_empty;
            if (!hideIfEmpty) {
                return true;
            }
            const name = typeof hideIfEmpty === "string" ? hideIfEmpty : column.name;
            return records.some((record) => !isEmpty(record.data[name]));
        });
    }
}

export class StockBarcodesCardsField extends X2ManyField {
    static components = {
        ...X2ManyField.components,
        ListRenderer: StockBarcodesCardsListRenderer,
    };
}

registry.category("fields").add("stock_barcodes_cards", {
    ...x2ManyField,
    component: StockBarcodesCardsField,
});
