from odoo import models, fields


class DocumentsFolder(models.Model):
    _inherit = "documents.folder"

    x_boiler_book_bb = fields.Many2one(
        comodel_name="x_boiler_book_bb",
        string="Kesselbuch ",
        help="Link to the related Kesselbuch entry",
        store=True,
    )
