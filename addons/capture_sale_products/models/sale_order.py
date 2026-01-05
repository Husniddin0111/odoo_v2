# -*- coding: utf-8 -*-
from odoo import models, fields

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    x_studio_anfragebestelldatum = fields.Date(
        string="Anfragebestelldatum",
        help="Inquiry or order date (previously Studio field).",
    )
