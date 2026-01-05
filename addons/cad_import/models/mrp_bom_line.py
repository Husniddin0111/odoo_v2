from odoo import models, fields


class MrpBomLine(models.Model):
    _inherit = 'mrp.bom.line'

    x_commission_tag = fields.Char(string="Kommissionstag", store=True)
