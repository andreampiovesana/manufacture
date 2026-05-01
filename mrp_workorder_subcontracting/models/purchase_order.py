# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class PurchaseOrder(models.Model):
    _inherit = "purchase.order"

    picking_sub_out_count = fields.Integer(
        compute="_compute_sub_picking_out",
        string="Subcontract Out Count",
        default=0,
    )
    picking_sub_out_ids = fields.Many2many(
        comodel_name="stock.picking",
        compute="_compute_sub_picking_out",
        string="Subcontract Outgoing Pickings",
        copy=False,
    )
    is_subcontracting = fields.Boolean(
        string="Subcontracting",
        related="order_type.is_subcontracting",
    )
    subcontract_location_id = fields.Many2one(
        comodel_name="stock.location",
        string="Subcontract Location",
        index=True,
    )
    mrp_subcontracting = fields.Boolean(
        string="Mrp subcontracting",
        compute="_compute_mrp_subcontracting",
    )

    def _compute_mrp_subcontracting(self):
        for po in self:
            if po.mapped("order_line").mapped("workorder_id"):
                po.mrp_subcontracting = True
            else:
                po.mrp_subcontracting = False

    def _compute_sub_picking_out(self):
        sm = self.env["stock.move"]
        for order in self:
            pickings = sm.search(
                [("subcontract_line_id.order_id", "=", order.id)]
            ).mapped("picking_id")
            order.picking_sub_out_ids = pickings
            order.picking_sub_out_count = len(pickings)

    @api.onchange("partner_id")
    def onchange_partner_id(self):
        res = super().onchange_partner_id()
        if self.is_subcontracting and self.partner_id.subcontract_location_id:
            self.subcontract_location_id = self.partner_id.subcontract_location_id.id
        else:
            self.subcontract_location_id = False
        return res

    @api.onchange("order_type")
    def onchange_order_type(self):
        res = super().onchange_order_type()
        if self.is_subcontracting and self.partner_id.subcontract_location_id:
            self.subcontract_location_id = self.partner_id.subcontract_location_id.id
        else:
            self.subcontract_location_id = False
        return res

    def action_view_subcontract_picking_out(self):
        action = self.env["ir.actions.actions"]._for_xml_id(
            "stock.action_picking_tree_all"
        )
        action["context"] = {}
        pick_ids = self.picking_sub_out_ids
        if not pick_ids or len(pick_ids) > 1:
            action["domain"] = f"[('id','in',{pick_ids.ids})]"
        elif len(pick_ids) == 1:
            res = self.env.ref("stock.view_picking_form", False)
            form_view = [(res and res.id or False, "form")]
            if "views" in action:
                action["views"] = form_view + [
                    (state, view) for state, view in action["views"] if view != "form"
                ]
            else:
                action["views"] = form_view
            action["res_id"] = pick_ids.id
        return action

    def action_purchase_receive(self):
        if self.order_type.sub_out_picking_type_id:
            if not self.picking_sub_out_ids.filtered(lambda p: p.state == "done"):
                raise UserError(
                    _(
                        "You have to confirm Picking Out before proceeding"
                        " with material receipt"
                    )
                )
            wizard = self.env["purchase.subcontract.receive.wizard"].create(
                {"order_id": self.id}
            )
            wizard.onchange_order_id()
            return {
                "name": "Subcontract Receive Wizard",
                "view_type": "form",
                "view_mode": "form",
                "res_model": "purchase.subcontract.receive.wizard",
                "type": "ir.actions.act_window",
                "res_id": wizard.id,
                "target": "new",
            }

    def _create_sub_in_picking(self):
        self.ensure_one()
        if not self.subcontract_location_id:
            raise UserError(_("Missing subcontractor location id"))
        sm = self.env["stock.move"]
        picking_in = self.env["stock.picking"].create(
            {
                "partner_id": self.partner_id.id,
                "picking_type_id": self.order_type.sub_in_picking_type_id.id,
                "location_id": self.subcontract_location_id.id,
                "location_dest_id": (
                    self.order_type.sub_in_picking_type_id.default_location_dest_id.id
                ),
            }
        )
        for line in self.order_line:
            sm.create(
                {
                    "picking_id": picking_in.id,
                    "product_id": line.production_product_id.id,
                    "name": line.name,
                    "description_picking": line.name,
                    "product_uom": line.production_product_id.uom_id.id,
                    "product_uom_qty": line.product_qty,
                    "location_id": picking_in.location_id.id,
                    "location_dest_id": picking_in.location_dest_id.id,
                    "purchase_line_id": line.id,
                }
            )

    def _create_sub_out_picking(self):
        self.ensure_one()
        location_id = self.order_type.sub_out_picking_type_id.default_location_src_id.id
        if not location_id:
            raise UserError(_("Missing default location id"))
        if not self.subcontract_location_id:
            self.subcontract_location_id = self.partner_id.subcontract_location_id.id
        location_dest_id = self.subcontract_location_id.id
        if not location_dest_id:
            raise UserError(_("Missing default subcontract location id"))
        out_moves = []
        line_location_id = False
        now = fields.Datetime.now()
        for po_line in self.order_line:
            if po_line.workorder_id:
                wo = po_line.workorder_id
                if wo.subcontract_send_finished:
                    product = wo.production_id.product_id
                    out_moves.append(
                        (
                            0,
                            0,
                            {
                                "name": product.name,
                                "product_id": product.id,
                                "product_uom": product.uom_id.id,
                                "product_uom_qty": wo.production_id.product_qty,
                                "date": now,
                                "state": "confirmed",
                                "location_id": location_id,
                                "location_dest_id": location_dest_id,
                                "subcontract_line_id": po_line.id,
                            },
                        )
                    )
                else:
                    raw_ids = wo.move_raw_ids or wo.production_id.move_raw_ids
                    for move in raw_ids:
                        if move.picking_id:
                            continue
                        if not line_location_id:
                            line_location_id = move.location_id.id
                        elif line_location_id != move.location_id.id:
                            raise UserError(
                                _("All moves must come from the same location id")
                            )
                        out_moves.append(
                            (
                                0,
                                0,
                                {
                                    "name": move.product_id.name,
                                    "product_id": move.product_id.id,
                                    "product_uom": move.product_uom.id,
                                    "product_uom_qty": move.product_qty,
                                    "date": move.date,
                                    "state": "confirmed",
                                    "location_id": line_location_id,
                                    "location_dest_id": location_dest_id,
                                    "subcontract_line_id": po_line.id,
                                },
                            )
                        )
            else:
                if not po_line.production_product_id:
                    raise UserError(_("Lines without product to sent"))
                out_moves.append(
                    (
                        0,
                        0,
                        {
                            "name": po_line.production_product_id.name,
                            "product_id": po_line.production_product_id.id,
                            "product_uom": po_line.production_product_id.uom_id.id,
                            "product_uom_qty": po_line.product_qty,
                            "date": now,
                            "state": "confirmed",
                            "location_id": location_id,
                            "location_dest_id": location_dest_id,
                            "subcontract_line_id": po_line.id,
                        },
                    )
                )
        if out_moves:
            picking_out = self.env["stock.picking"].create(
                {
                    "partner_id": self.partner_id.id,
                    "picking_type_id": self.order_type.sub_out_picking_type_id.id,
                    "location_id": location_id,
                    "location_dest_id": location_dest_id,
                    "move_ids": out_moves,
                }
            )
            self.picking_sub_out_ids = [(4, picking_out.id)]

    def button_confirm(self):
        for order in self:
            if order.order_type.sub_in_picking_type_id:
                order._create_sub_in_picking()
            if order.order_type.sub_out_picking_type_id:
                order._create_sub_out_picking()
        return super().button_confirm()
