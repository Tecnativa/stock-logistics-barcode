# Copyright 2026 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from odoo import models


class StockCaptureSession(models.TransientModel):
    _inherit = "stock.capture.session"

    def _barcode_screen(self):
        """The session in the context of its cards, which find their screen
        there (``capture_session_id``): the web client evaluates the context of
        the cards without the values of the screen, so it never reaches them
        when the screen is read, at its first load or after an action"""
        if len(self) != 1:
            return self
        return self.with_context(capture_session_id=self.id)

    def web_read(self, specification):
        return super(StockCaptureSession, self._barcode_screen()).web_read(
            specification
        )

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
        view = self.env.ref("stock_barcodes.stock_capture_session_view_form")
        if self.profile_id.cards_on_wide_screens:
            view = self.env.ref("stock_barcodes.stock_capture_session_view_form_cards")
        action.update(
            name=self.document_name,
            res_id=self.id,
            views=[(view.id, "form")],
        )
        return action

    def _capture_after_validate(self):
        """Back to the transfers of the operation type ready to read, or the
        batches in progress for a batch, unless the document has an action of
        its own once done (e.g. a manufacturing order shows itself). The action
        opens on a new breadcrumb, leaving the validated screen behind"""
        document = self._capture_document()
        action = document._capture_done_action(self)
        if action:
            # Without the context of the screen, e.g. the default record
            # action of the document carries it
            action.pop("context", None)
        elif document._name == "stock.picking.batch":
            action = document.picking_type_id.action_barcode_ready_batches()
        elif "picking_type_id" in document._fields and document.picking_type_id:
            action = document.picking_type_id.action_barcode_ready_pickings()
        else:
            return super()._capture_after_validate()
        action["target"] = "main"
        return action

    def action_open_menu(self):
        return self.env["ir.actions.actions"]._for_xml_id(
            "stock_barcodes.action_stock_barcodes_main_menu"
        )
