# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import fields, models


class StockMove(models.Model):
    _inherit = "stock.move"

    subcontract_line_id = fields.Many2one(
        comodel_name="purchase.order.line",
        string="Subcontract Order Line",
        ondelete="set null",
        index=True,
        readonly=True,
    )
    subcontract_move_id = fields.Many2one(
        comodel_name="stock.move",
        string="Subcontract move of",
        ondelete="set null",
        index=True,
        readonly=True,
    )
