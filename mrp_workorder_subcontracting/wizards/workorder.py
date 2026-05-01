# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class WorkorderAssignSubcontract(models.TransientModel):
    _name = "workorder.assign.subcontract.wizard"
    _description = "Wizard - Assign Workorder To Subcontract"

    partner_id = fields.Many2one(
        comodel_name="res.partner",
        string="Partner",
    )
    type_id = fields.Many2one(
        comodel_name="purchase.order.type",
        string="Purchase Type",
    )
    purchase_order_id = fields.Many2one(
        comodel_name="purchase.order",
        string="Purchase Order",
    )
    new_purchase_order = fields.Boolean(
        string="New Purchase Order?",
        default=True,
    )
    workorder_ids = fields.Many2many(
        comodel_name="mrp.workorder",
        string="Work Orders",
    )
    location_id = fields.Many2one(
        comodel_name="stock.location",
        string="Source Location",
        required=True,
    )
    location_dest_id = fields.Many2one(
        comodel_name="stock.location",
        string="Destination",
        required=True,
    )
    date_finished = fields.Datetime(
        string="Scheduled Date Finished",
        required=True,
    )

    @api.onchange("purchase_order_id", "workorder_ids")
    def _onchange_purchase_order(self):
        if self.purchase_order_id:
            self.partner_id = self.purchase_order_id.partner_id

    @api.onchange("partner_id")
    def onchange_partner(self):
        if self.partner_id.subcontract_location_id:
            self.location_dest_id = self.partner_id.subcontract_location_id
        else:
            self.location_dest_id = False

    @api.onchange("type_id")
    def onchange_type(self):
        self.location_id = (
            self.type_id.sub_out_picking_type_id.default_location_src_id.id
        )

    @api.model
    def default_get(self, field_names):
        return super().default_get(field_names)

    @api.onchange("workorder_ids")
    def onchange_workorder_ids(self):
        if self.workorder_ids:
            wo = self.workorder_ids[0]
            if not self.location_id and wo.move_raw_ids:
                self.location_id = wo.move_raw_ids[0].location_id
            if (
                not self.date_finished
                or self.date_finished > wo.production_id.date_finished
            ):
                self.date_finished = wo.production_id.date_finished
            if not self.partner_id:
                self.partner_id = wo.subcontract_partner_id
                self.onchange_partner()

    def _reopen_form(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "res_model": self._name,
            "res_id": self.id,
            "view_type": "form",
            "view_mode": "form",
            "target": "new",
        }

    def _prepare_po_vals(self, workorder):
        currency_id = (
            self.partner_id.property_purchase_currency_id.id
            or self.env.company.currency_id.id
        )
        return {
            "partner_id": self.partner_id.id,
            "date_planned": self.date_finished,
            "order_type": self.type_id.id,
            "subcontract_location_id": self.location_dest_id.id,
            "origin": _("subcontract"),
            "payment_term_id": self.partner_id.property_supplier_payment_term_id.id,
            "fiscal_position_id": self.partner_id.property_account_position_id.id,
            "currency_id": currency_id,
        }

    def _prepare_po_line_vals(self, workorder):
        return {
            "order_id": self.purchase_order_id.id,
            "product_id": workorder.subcontract_product_id.id,
            "product_qty": workorder.production_id.product_qty,
            "product_uom": workorder.subcontract_product_id.uom_id.id,
            "price_unit": 0,
            "date_planned": self.date_finished,
            "name": workorder.name,
            "production_id": workorder.production_id.id,
            "production_product_id": workorder.production_id.product_id.id,
            "workorder_id": workorder.id,
        }

    def assign(self):
        po = self.env["purchase.order"]
        pol = self.env["purchase.order.line"]
        if not self.workorder_ids:
            raise UserError(_("No Work Orders found!"))
        workorders = self.workorder_ids
        for wo in workorders:
            if wo.subcontract_line_id:
                workorders -= wo
                continue
            if not wo.subcontract_ok:
                raise UserError(
                    _("Not Subcontract workorder: %s") % wo.product_id.display_name
                )
            if wo.subcontract_partner_id != self.partner_id:
                raise UserError(
                    _("Subcontract partner not match for workorder: %s")
                    % wo.product_id.display_name
                )
            if not wo.subcontract_product_id:
                raise UserError(
                    _("No subcontract product found for workorder: %s")
                    % wo.product_id.display_name
                )
            if self.new_purchase_order:
                if not self.purchase_order_id:
                    po_vals = self._prepare_po_vals(wo)
                    self.purchase_order_id = po.create(po_vals)
            po_line_vals = self._prepare_po_line_vals(wo)
            po_line = pol.create(po_line_vals)
            po_line.name = wo.subcontract_product_id.product_tmpl_id.name
            wo.subcontract_line_id = po_line.id
        return {
            "name": _("Purchase Order"),
            "res_model": "purchase.order",
            "type": "ir.actions.act_window",
            "res_id": self.purchase_order_id.id,
            "views": [(self.env.ref("purchase.purchase_order_form").id, "form")],
        }
