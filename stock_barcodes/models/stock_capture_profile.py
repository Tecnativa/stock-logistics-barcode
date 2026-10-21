# Copyright 2026 Tecnativa - Carlos Dauden
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from odoo import fields, models


class StockCaptureProfile(models.Model):
    _inherit = "stock.capture.profile"

    cards_on_wide_screens = fields.Boolean(
        help="Show the pending operations as cards on wide screens too, "
        "instead of a table. The cards spread their content to the right "
        "when they have room.",
    )
