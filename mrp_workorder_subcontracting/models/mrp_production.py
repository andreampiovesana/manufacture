# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import _, fields, models
from odoo.exceptions import UserError


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    subcontract_workorder_count = fields.Integer(
        string="Subcontract Work Orders",
        compute="_compute_subcontract_workorder",
    )
    subcontract_sent_count = fields.Integer(
        string="Subcontract Sent",
        compute="_compute_subcontract_workorder",
    )

    def _compute_subcontract_workorder(self):
        stock_move = self.env["stock.move"]
        for production in self:
            sub_wos = production.workorder_ids.filtered(lambda w: w.subcontract_ok)
            production.subcontract_workorder_count = len(sub_wos)
            sent_count = 0
            for wo in sub_wos:
                if wo.subcontract_line_id:
                    moves = stock_move.search(
                        [
                            ("subcontract_line_id", "=", wo.subcontract_line_id.id),
                        ]
                    )
                    pickings = moves.mapped("picking_id")
                    if pickings.filtered(lambda p: p.state == "done"):
                        sent_count += 1
            production.subcontract_sent_count = sent_count

    def action_view_subcontract_workorders(self):
        self.ensure_one()
        sub_wos = self.workorder_ids.filtered(lambda w: w.subcontract_ok)
        action = self.env["ir.actions.actions"]._for_xml_id(
            "mrp.action_mrp_workorder_production_specific"
        )
        action["domain"] = [("id", "in", sub_wos.ids)]
        action["context"] = {}
        return action

    def action_create_subcontract_order(self):
        self.ensure_one()
        sub_wos = self.workorder_ids.filtered(
            lambda w: w.subcontract_ok and not w.subcontract_line_id
        )
        if not sub_wos:
            raise UserError(
                _(
                    "No subcontract work orders available. All subcontract"
                    " work orders have already been assigned."
                )
            )
        return {
            "name": _("Create Subcontract Order"),
            "type": "ir.actions.act_window",
            "res_model": "workorder.assign.subcontract.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_workorder_ids": sub_wos.ids,
            },
        }
