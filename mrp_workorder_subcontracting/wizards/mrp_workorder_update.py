# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class MrpWorkorderUpdate(models.TransientModel):
    _name = "mrp.workorder.update"
    _description = "Update Workorders"

    mrp_workorder_ids = fields.Many2many(
        comodel_name="mrp.workorder",
        relation="mrp_workorder_compute_rel",
        column1="wizard_id",
        column2="mrp_workorder_id",
        string="Workorder Lines",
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
        wo_ids = self.env.context.get("active_ids", False)
        res["mrp_workorder_ids"] = self.env["mrp.workorder"].browse(wo_ids)
        return res

    def workorder_update(self):
        for wo in self.mrp_workorder_ids:
            wo.subcontract_ok = self.new_subcontract_ok
            wo.subcontract_send_finished = self.new_subcontract_send_finished
            if self.new_subcontract_partner_id:
                wo.subcontract_partner_id = self.new_subcontract_partner_id.id
            if self.new_subcontract_product_id:
                wo.subcontract_product_id = self.new_subcontract_product_id.id
        return True
