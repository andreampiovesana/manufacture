# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import fields, models


class PurchaseOrderType(models.Model):
    _inherit = "purchase.order.type"

    sub_out_picking_type_id = fields.Many2one(
        comodel_name="stock.picking.type",
        string="Subcontract Out Picking Type",
    )
    sub_in_picking_type_id = fields.Many2one(
        comodel_name="stock.picking.type",
        string="Subcontract In Picking Type",
    )
    is_subcontracting = fields.Boolean(
        string="Is a subcontracting picking",
        default=False,
    )
