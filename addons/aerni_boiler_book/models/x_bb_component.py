from odoo import models, fields, api, _


class XBBComponent(models.Model):
    _name = 'x_bb_component'
    _description = 'Komponente'
    _inherit = ['mail.thread', 'mail.activity.mixin']  # Add these
    _order = 'create_date desc'
    _rec_name = 'x_name'

    x_name = fields.Char(
        string='Name',
    )
