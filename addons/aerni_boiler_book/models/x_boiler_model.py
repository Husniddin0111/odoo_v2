from odoo import models, fields, api, _


class XBBBoilerModels(models.Model):
    _name = 'x_boiler_models'
    _description = 'Kessel Typen'
    _inherit = ['mail.thread', 'mail.activity.mixin']  # Add these
    _order = 'create_date desc'
    _rec_name = 'x_name'

    x_name = fields.Char(
        string='Name',
        required=True,
    )
