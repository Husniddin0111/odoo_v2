from odoo import models, fields, api


class XBBProductProduct(models.Model):
    _inherit = 'product.product'

    x_datasheet_product = fields.Char(string="Datenblatt Variante")
    x_datasheet_template = fields.Char(string="Datenblatt Vorlage")
