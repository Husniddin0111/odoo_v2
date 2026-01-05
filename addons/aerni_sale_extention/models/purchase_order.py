from odoo import models, fields


class PurchaseOrder(models.Model):

    _inherit = "purchase.order"

    is_apply_discount_all_lines = fields.Boolean(string="Rabatt für alle Zeilen anwenden")