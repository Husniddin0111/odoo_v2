from odoo import models, fields, api


class XBBDoctype(models.Model):
    _name = 'x_bb_doctype'  # Inherit existing model
    _description = 'Dokumenttyp'
    _inherit = ['mail.thread', 'mail.activity.mixin']  # Add these
    _rec_name = 'x_name'

    _order = 'create_date desc'

    x_name = fields.Char(
        string="Name",
    )

    x_sequence = fields.Integer(
        string="Sequenz",

    )
