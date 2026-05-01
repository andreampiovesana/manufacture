# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class MrpWorkorder(models.Model):
    _inherit = "mrp.workorder"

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
    subcontract_line_id = fields.Many2one(
        comodel_name="purchase.order.line",
        string="Subcontract Order Line",
    )
    subcontract_purchase_order_id = fields.Many2one(
        comodel_name="purchase.order",
        string="Subcontract Purchase Order",
        related="subcontract_line_id.order_id",
        readonly=True,
    )
    subcontract_sent = fields.Boolean(
        string="Sent to Subcontractor",
        compute="_compute_subcontract_sent",
    )

    def _compute_subcontract_sent(self):
        stock_move = self.env["stock.move"]
        for wo in self:
            if wo.subcontract_line_id:
                moves = stock_move.search(
                    [
                        ("subcontract_line_id", "=", wo.subcontract_line_id.id),
                    ]
                )
                pickings = moves.mapped("picking_id")
                wo.subcontract_sent = bool(
                    pickings.filtered(lambda p: p.state == "done")
                )
            else:
                wo.subcontract_sent = False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            op_id = vals.get("operation_id", False)
            if op_id:
                operation_id = self.env["mrp.routing.workcenter"].browse(op_id)
                vals["subcontract_ok"] = operation_id.subcontract_ok or False
                vals["subcontract_partner_id"] = (
                    operation_id.subcontract_partner_id.id or False
                )
                vals["subcontract_product_id"] = (
                    operation_id.subcontract_product_id.id or False
                )
                vals["subcontract_send_finished"] = (
                    operation_id.subcontract_send_finished or False
                )
        return super().create(vals_list)
