# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import _, fields, models
from odoo.exceptions import UserError
from odoo.tools.float_utils import float_round


class StockPicking(models.Model):
    _inherit = "stock.picking"

    def _check_previous_workorders_done(self):
        """Check that all previous work orders are done before sending
        materials to the subcontractor."""
        workorders = self.move_ids.mapped("subcontract_line_id").mapped("workorder_id")
        for wo in workorders:
            previous_wos = wo.production_id.workorder_ids.filtered(
                lambda w, wo=wo: w.sequence < wo.sequence and w.id != wo.id
            )
            not_done = previous_wos.filtered(
                lambda w: w.state not in ("done", "cancel")
            )
            if not_done:
                raise UserError(
                    _(
                        "Cannot send materials for work order '%(wo_name)s'"
                        " because the previous work order '%(prev_name)s'"
                        " is not yet completed.",
                        wo_name=wo.display_name,
                        prev_name=not_done[0].display_name,
                    )
                )

    def button_validate(self):
        pot = self.env["purchase.order.type"]
        spt_sub_ids = (
            pot.search([("sub_out_picking_type_id", "!=", False)])
            .mapped("sub_out_picking_type_id")
            .ids
        )
        if self.picking_type_id.id in spt_sub_ids:
            self._check_previous_workorders_done()
        res = super().button_validate()
        if self.picking_type_id.id in spt_sub_ids:
            sub_move_ids = (
                self.move_ids.mapped("subcontract_line_id")
                .mapped("workorder_id")
                .mapped("move_raw_ids")
            )
            for move in sub_move_ids:
                move.location_id = self.location_dest_id
        return res

    def action_done(self):
        res = super().action_done()
        for picking in self:
            lines_to_return = picking.move_ids_without_package.filtered(
                lambda m: m.subcontract_line_id and m.state == "done"
            )
            if lines_to_return:
                po = lines_to_return.mapped("subcontract_line_id").mapped("order_id")
                picking_type_id = po.order_type.sub_in_picking_type_id.id
                new_picking = picking.copy(
                    {
                        "move_ids": [],
                        "picking_type_id": picking_type_id,
                        "state": "draft",
                        "origin": _("Return of %s") % picking.name,
                        "location_id": picking.location_dest_id.id,
                        "location_dest_id": picking.location_id.id,
                    }
                )
                new_picking.message_post_with_view(
                    "mail.message_origin_link",
                    values={"self": new_picking, "origin": picking},
                    subtype_id=self.env.ref("mail.mt_note").id,
                )
                for return_line in lines_to_return:
                    quantity = return_line.product_qty - sum(
                        return_line.move_dest_ids.filtered(
                            lambda m: m.state
                            in ["partially_available", "assigned", "done"]
                        )
                        .mapped("move_line_ids")
                        .mapped("product_qty")
                    )
                    quantity = float_round(
                        quantity,
                        precision_rounding=return_line.product_id.uom_id.rounding,
                    )
                    if quantity:
                        vals = self._prepare_subcontract_move_default_values(
                            return_line, new_picking
                        )
                        r = return_line.copy(vals)
                        vals = {
                            "purchase_line_id": r.subcontract_line_id.id,
                            "subcontract_line_id": False,
                            "subcontract_move_id": return_line.id,
                        }
                        r.write(vals)
                new_picking.action_confirm()
                new_picking.action_assign()
        return res

    def _prepare_subcontract_move_default_values(self, return_line, new_picking):
        vals = {
            "product_id": return_line.product_id.id,
            "product_uom_qty": return_line.product_uom_qty,
            "product_uom": return_line.product_id.uom_id.id,
            "picking_id": new_picking.id,
            "state": "draft",
            "date": fields.Datetime.now(),
            "location_id": return_line.location_dest_id.id,
            "location_dest_id": return_line.location_id.id,
            "picking_type_id": new_picking.picking_type_id.id,
            "warehouse_id": new_picking.picking_type_id.warehouse_id.id,
            "procure_method": "make_to_stock",
        }
        return vals
