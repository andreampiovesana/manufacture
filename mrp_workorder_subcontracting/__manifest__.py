# Copyright (C) 2026 Openindustry.it (https://openindustry.it).
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl.html).
{
    "name": "Mrp Workorder Subcontracting",
    "version": "18.0.22.0.0",
    "license": "AGPL-3",
    "summary": """
        Mrp Workorder Subcontracting
    """,
    "category": "Manufacturing",
    "company": "https://openindustry.it",
    "author": "Openindustry.it, Odoo Community Association (OCA)",
    "maintainers": ["andreampiovesana"],
    "support": "ruben.tonetto@gmail.com,andrea.m.piovesana@gmail.com,mf2965@gmail.com",
    "website": "https://github.com/OCA/manufacture",
    "depends": [
        "mrp",
        "purchase_stock",
        "purchase_order_type",
    ],
    "data": [
        "security/ir.model.access.csv",
        "data/stock_picking_type.xml",
        "data/purchase_order_type.xml",
        "views/partner.xml",
        "views/purchase_order_type.xml",
        "views/purchase_order.xml",
        "views/mrp_production.xml",
        "views/mrp_routing_workcenter.xml",
        "views/mrp_workorder.xml",
        "wizards/workorder.xml",
        "wizards/mrp_routing_update_view.xml",
        "wizards/mrp_workorder_update_view.xml",
        "wizards/purchase_receive.xml",
    ],
    "application": False,
    "installable": True,
    "auto_install": False,
    "price": 0.00,
    "currency": "EUR",
}
