# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import fields, models


class ResPartner(models.Model):
    _inherit = "res.partner"

    subcontract_location_id = fields.Many2one(
        comodel_name="stock.location",
        string="Subcontract Location",
        index=True,
    )
