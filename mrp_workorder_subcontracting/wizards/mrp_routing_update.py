# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class MrpRoutingUpdate(models.TransientModel):
    _name = "mrp.routing.update"
    _description = "Update Routing Lines"

    routing_ids = fields.Many2many(
        comodel_name="mrp.routing.workcenter",
        string="Routings",
    )
    new_subcontract_product_id = fields.Many2one(
        comodel_name="product.product",
        string="Subcontracting Product",
    )
    new_subcontract_ok = fields.Boolean(
        string="Subcontracting Production",
        default=False,
    )
    new_subcontract_partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Subcontracting Partner",
    )
    new_subcontract_send_finished = fields.Boolean(
        string="Send Finished Product",
        default=False,
    )

    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)
        mrw_ids = self.env.context.get("active_ids", False)
        res["routing_ids"] = self.env["mrp.routing.workcenter"].browse(mrw_ids)
        return res

    def routing_update(self):
        for ro in self.routing_ids:
            ro.subcontract_ok = self.new_subcontract_ok
            ro.subcontract_send_finished = self.new_subcontract_send_finished
            if self.new_subcontract_partner_id:
                ro.subcontract_partner_id = self.new_subcontract_partner_id.id
            if self.new_subcontract_product_id:
                ro.subcontract_product_id = self.new_subcontract_product_id.id
        return True
