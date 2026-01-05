from odoo import models, fields, api, _


class XBBChapter(models.Model):
    _name = 'x_bb_chapter'
    _description = 'Kapitel'
    _inherit = ['mail.thread', 'mail.activity.mixin']  # Add these
    _order = 'create_date desc'
    _rec_name = 'x_name'

    x_name = fields.Char(
        string="Name",  # Display Name
    )

    x_sequence = fields.Integer(
        string="Sequenz",
    )
