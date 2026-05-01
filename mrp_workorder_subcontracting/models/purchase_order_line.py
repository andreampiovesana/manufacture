# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class PurchaseOrderLine(models.Model):
    _inherit = "purchase.order.line"

    workorder_id = fields.Many2one(
        comodel_name="mrp.workorder",
        string="Work Order",
        index=True,
    )
    production_id = fields.Many2one(
        related="workorder_id.production_id",
        string="Manufacturing Order",
    )
    production_product_id = fields.Many2one(
        comodel_name="product.product",
        string="Manufacturing Product",
    )

    def unlink(self):
        sm = self.env["stock.move"]
        for line in self:
            if line.order_id.order_type.sub_out_picking_type_id:
                sm.search([("subcontract_line_id", "=", line.id)]).unlink()
        return super().unlink()

    @api.depends("move_ids.state", "move_ids.product_uom_qty", "move_ids.product_uom")
    def _compute_qty_received(self):
        stock_lines = self.filtered(
            lambda order_line: order_line.qty_received_method == "stock_moves"
        )
        super(PurchaseOrderLine, self - stock_lines)._compute_qty_received()
        if not stock_lines:
            return
        for line in stock_lines:
            total = 0.0
            for move in line.move_ids.filtered(
                lambda m, line=line: m.product_id == line.product_id
            ):
                if move.state == "done":
                    if move.location_dest_id.usage == "supplier":
                        if move.to_refund:
                            total -= move.product_uom._compute_quantity(
                                move.product_uom_qty,
                                line.product_uom,
                                rounding_method="HALF-UP",
                            )
                    elif (
                        move.origin_returned_move_id
                        and move.origin_returned_move_id._is_dropshipped()
                        and not move._is_dropshipped_returned()
                    ):
                        pass
                    elif (
                        move.location_dest_id.usage == "internal"
                        and move.location_id.usage != "supplier"
                        and move.location_dest_id
                        not in self.env["stock.location"].search(
                            [
                                (
                                    "id",
                                    "child_of",
                                    move.warehouse_id.view_location_id.id,
                                )
                            ]
                        )
                    ):
                        if move.to_refund:
                            total -= move.product_uom._compute_quantity(
                                move.product_uom_qty,
                                line.product_uom,
                                rounding_method="HALF-UP",
                            )
                    else:
                        total += move.product_uom._compute_quantity(
                            move.product_uom_qty,
                            line.product_uom,
                            rounding_method="HALF-UP",
                        )
            line._track_qty_received(total)
            line.qty_received = total
