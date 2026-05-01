# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import api, fields, models


class PurchaseSubcontractReceiveWizard(models.TransientModel):
    _name = "purchase.subcontract.receive.wizard"
    _description = "Wizard - Subcontract Purchase Receive"

    name = fields.Char(
        string="Name",
        related="order_id.name",
    )
    order_id = fields.Many2one(
        comodel_name="purchase.order",
        string="Subcontract Order",
    )
    line_ids = fields.One2many(
        comodel_name="purchase.subcontract.receive.line.wizard",
        inverse_name="wizard_id",
        string="Lines",
    )
    date_received = fields.Datetime(
        string="Date Received Material",
        required=True,
        default=fields.Datetime.now,
    )

    def fill_quantities(self):
        for line in self.line_ids:
            if line.qty_remaining > 0:
                line.qty_received = line.qty_remaining
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_type": "form",
            "view_mode": "form",
            "target": "new",
        }

    @api.onchange("order_id")
    def onchange_order_id(self):
        if not self.order_id:
            return
        lines = []
        for po_line in self.order_id.order_line:
            qty_remaining = po_line.product_qty - po_line.qty_received
            if qty_remaining <= 0:
                continue
            lines.append(
                (
                    0,
                    0,
                    {
                        "purchase_line_id": po_line.id,
                        "workorder_id": po_line.workorder_id.id,
                        "product_id": po_line.production_product_id.id,
                        "qty_remaining": qty_remaining,
                    },
                )
            )
        self.write({"line_ids": lines})

    def process(self):
        lines_to_do = self.line_ids.filtered(lambda line: line.qty_received > 0)
        if not lines_to_do:
            return
        picking_data = {
            "partner_id": self.order_id.partner_id.id,
            "picking_type_id": self.order_id.order_type.sub_in_picking_type_id.id,
            "location_id": self.order_id.subcontract_location_id.id,
            "location_dest_id": (
                self.order_id.order_type.sub_in_picking_type_id.default_location_dest_id.id
            ),
        }
        picking_in = self.env["stock.picking"].create(picking_data)
        wo_lines = lines_to_do.filtered(lambda rec: rec.workorder_id)
        pp_lines = lines_to_do.filtered(
            lambda rec: not rec.workorder_id and rec.product_id
        )
        if pp_lines:
            for line in pp_lines:
                move_data = {
                    "picking_id": picking_in.id,
                    "product_id": line.product_id.id,
                    "name": line.product_id.name,
                    "product_uom": line.product_id.uom_id.id,
                    "product_uom_qty": line.qty_received,
                    "location_id": picking_in.location_id.id,
                    "location_dest_id": picking_in.location_dest_id.id,
                    "purchase_line_id": line.purchase_line_id.id,
                }
                self.env["stock.move"].create(move_data)
        if wo_lines:
            wos = self.env["mrp.workorder"]
            finished_move_ids = []
            for line in wo_lines:
                production = line.workorder_id.production_id
                finished_moves = production.move_finished_ids.filtered(
                    lambda m: m.state not in ["done", "cancel"]
                )
                for fin in finished_moves:
                    lot_id = False
                    if fin.sale_line_id.lot_id:
                        lot_id = fin.sale_line_id.lot_id.id
                    fin.write(
                        {
                            "purchase_line_id": line.purchase_line_id.id,
                            "lot_id": lot_id,
                        }
                    )
                line.workorder_id.qty_producing = line.qty_received
                production.qty_producing = line.qty_received
                wos |= line.workorder_id
                line.workorder_id.button_finish()
                finished_move_ids += finished_moves.ids

            wos.mapped("production_id")._post_inventory()

            move_ids = self.env["stock.move"].browse(finished_move_ids)
            move_ids.write({"picking_id": picking_in.id})
            for line_id in move_ids.move_line_ids:
                lot_id = False
                if line_id.move_id.sale_line_id.lot_id:
                    lot_id = line_id.move_id.sale_line_id.lot_id.id
                line_id.write(
                    {
                        "picking_id": picking_in.id,
                        "lot_id": lot_id,
                    }
                )
            # Mark productions as done when all their workorders
            # are completed (done/cancel) with no remaining qty.
            productions_to_check = wo_lines.mapped("workorder_id.production_id")
            for production in productions_to_check:
                all_done = all(
                    wo.state in ("done", "cancel") for wo in production.workorder_ids
                )
                if all_done:
                    production.button_mark_done()
        # Update qty_received on purchase order lines using
        # qty_received_manual to avoid issues with computed field
        # recomputation (PO line product is a service, method=manual).
        for line in lines_to_do:
            line.purchase_line_id.qty_received_manual = (
                line.purchase_line_id.qty_received_manual + line.qty_received
            )


class PurchaseSubcontractReceiveLineWizard(models.TransientModel):
    _name = "purchase.subcontract.receive.line.wizard"
    _description = "Wizard - Subcontract Purchase Receive Line"

    wizard_id = fields.Many2one(
        comodel_name="purchase.subcontract.receive.wizard",
    )
    purchase_line_id = fields.Many2one(
        comodel_name="purchase.order.line",
        string="Purchase Order Line",
    )
    workorder_id = fields.Many2one(
        comodel_name="mrp.workorder",
        string="Work Order",
    )
    product_id = fields.Many2one(
        comodel_name="product.product",
        string="Product",
    )
    qty_remaining = fields.Float(
        string="Remaining Qty",
        digits="Product Unit of Measure",
    )
    qty_received = fields.Float(
        string="Received Qty",
        digits="Product Unit of Measure",
    )
