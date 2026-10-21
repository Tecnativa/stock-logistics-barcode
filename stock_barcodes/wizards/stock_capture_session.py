# Copyright 2026 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from odoo import api, models
from odoo.tools.safe_eval import safe_eval


class StockCaptureSession(models.TransientModel):
    _inherit = "stock.capture.session"

    def _compute_cards(self):
        """In guided mode the current card comes first, highlighted"""
        res = super()._compute_cards()
        for session in self.filtered("guided"):
            if session.card_line_id in session.card_line_ids:
                session.card_line_ids = session.card_line_id | session.card_line_ids
            if session.card_move_id in session.card_move_ids:
                session.card_move_ids = session.card_move_id | session.card_move_ids
        return res

    def _capture_action(self):
        action = self.env["ir.actions.actions"]._for_xml_id(
            "stock_barcodes.action_capture_session"
        )
        context = action.get("context") or {}
        if isinstance(context, str):
            context = safe_eval(context)
        action.update(
            name=self.document_name,
            res_id=self.id,
            views=[(action["view_id"][0] if action.get("view_id") else False, "form")],
            context=dict(
                context, stock_barcodes_cards=self.profile_id.cards_on_wide_screens
            ),
        )
        return action

    @api.model
    def _get_view_cache_key(self, view_id=None, view_type="form", **options):
        key = super()._get_view_cache_key(view_id, view_type, **options)
        return key + (bool(self.env.context.get("stock_barcodes_cards")),)

    @api.model
    def _get_view(self, view_id=None, view_type="form", **options):
        """Pending operations as cards on wide screens too when the profile
        asks for it: the table otherwise"""
        arch, view = super()._get_view(view_id, view_type, **options)
        if view_type == "form" and self.env.context.get("stock_barcodes_cards"):
            for node in arch.xpath(
                "//field[@name='card_move_ids' or @name='card_line_ids']"
            ):
                node.set("mode", "kanban")
        return arch, view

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
