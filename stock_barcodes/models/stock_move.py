# Copyright 2026 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class StockMove(models.Model):
    _inherit = "stock.move"

    capture_card_current = fields.Boolean(
        compute="_compute_capture_card_current",
        help="Current card of the guided screen that shows it",
    )

    @api.depends_context("capture_session_id")
    def _compute_capture_card_current(self):
        session = self.env["stock.capture.session"].browse(
            self.env.context.get("capture_session_id")
        )
        current = session.exists() and session.guided and session.card_move_id
        for record in self:
            record.capture_card_current = bool(current) and record == current
