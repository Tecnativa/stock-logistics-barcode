# Copyright 2026 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class StockCaptureSession(models.TransientModel):
    _inherit = "stock.capture.session"

    guided_line_ids = fields.Many2many(
        comodel_name="stock.move.line",
        compute="_compute_guided_cards",
        string="Current Detailed Operation",
    )
    guided_move_ids = fields.Many2many(
        comodel_name="stock.move",
        compute="_compute_guided_cards",
        string="Current Operation",
    )

    @api.depends("guided", "card_line_id", "card_move_id")
    def _compute_guided_cards(self):
        """The current card shown on top in guided mode"""
        for session in self:
            session.guided_line_ids = session.guided and session.card_line_id
            session.guided_move_ids = session.guided and session.card_move_id

    def _capture_action(self):
        action = self.env["ir.actions.actions"]._for_xml_id(
            "stock_barcodes.action_capture_session"
        )
        action.update(
            name=self.document_name,
            res_id=self.id,
            views=[(action["view_id"][0] if action.get("view_id") else False, "form")],
        )
        return action

    def _capture_after_validate(self):
        """Back to the transfers of the operation type ready to read"""
        document = self._capture_document()
        if "picking_type_id" in document._fields and document.picking_type_id:
            action = document.picking_type_id.action_barcode_ready_pickings()
            # A new breadcrumb: the validated document is left behind
            action["target"] = "main"
            return action
        return super()._capture_after_validate()

    def action_open_menu(self):
        return self.env["ir.actions.actions"]._for_xml_id(
            "stock_barcodes.action_stock_barcodes_main_menu"
        )
