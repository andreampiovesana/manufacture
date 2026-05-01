# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import fields, models


class MrpRoutingWorkcenter(models.Model):
    _inherit = "mrp.routing.workcenter"

    subcontract_ok = fields.Boolean(
        string="Subcontract",
        default=False,
    )
    subcontract_partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Subcontract Partner",
    )
    subcontract_product_id = fields.Many2one(
        comodel_name="product.product",
        string="Subcontract Product",
    )
    subcontract_send_finished = fields.Boolean(
        string="Send Finished Product",
        default=False,
    )
