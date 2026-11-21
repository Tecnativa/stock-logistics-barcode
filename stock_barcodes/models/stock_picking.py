# Copyright 2019 Sergio Teruel <sergio.teruel@tecnativa.com>
# Copyright 2026 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from markupsafe import Markup

from odoo import api, models


class StockPicking(models.Model):
    _inherit = "stock.picking"

    @api.model
    def get_empty_list_help(self, help_message):
        """The list of transfers to read has a help of its own: the stock one offers
        to install the barcode application of Odoo Enterprise"""
        if not self.env.context.get("stock_barcodes_transfers"):
            return super().get_empty_list_help(help_message)
        return Markup('<p class="o_view_nocontent_smiling_face">%s</p><p>%s</p>') % (
            self.env._("No transfers ready to read"),
            self.env._(
                "Transfers of this operation type show here when their products are"
                " reserved."
            ),
        )

    def action_barcode_scan(self):
        """Open the barcode reading screen of the transfer"""
        return self.action_capture_open()
