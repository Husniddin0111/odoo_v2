from odoo import models, fields, api


class XBBDocument(models.Model):
    _name = 'x_bb_document'
    _description = 'Dokument'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'create_date desc'
    _rec_name = 'x_name'

    x_active = fields.Boolean(
        string="Aktiv ",
        default=True,
        tracking=True,
    )

    x_attachment_id = fields.Many2one(
        'ir.attachment',
        string="Attachment ",
        readonly=True,
        ondelete='set null',
        store=True,
        compute="_compute_recent_attachment",

    )

    x_attachments_link = fields.Many2many(
        'ir.attachment',
        string="Anhänge Link ",
        compute='_compute_attachments_link',
        readonly=True,
    )

    x_attachment_template = fields.Many2one(
        'ir.attachment',
        string="Anhang Vorlage ",
        ondelete='set null',

    )

    x_attachment_upload = fields.Many2one(
        'ir.attachment',
        string="Dateianhang ",
        ondelete='set null',
        tracking=True,

    )
    x_product_product = fields.Many2one('product.product', string="Produkt ", tracking=True,
                                        ondelete='set null', )
    x_product_template = fields.Many2one('product.template', string="Produkt ",
                                         ondelete='set null', )
    x_attachment_uploads = fields.Many2many('ir.attachment', string="Anhänge Upload ",
                                            tracking=True, )
    x_bb_chapter = fields.Many2one('x_bb_chapter', string="Kapitel  ", tracking=True,
                                   ondelete='set null', )
    x_bb_component = fields.Many2one('x_bb_component', string="Kesselbuch Komponente ",
                                     tracking=True, ondelete='set null', )
    x_bb_component_main = fields.Many2one('x_bb_component_main', string="Baugruppe ", tracking=True,
                                          ondelete='set null', )
    x_bb_doctype = fields.Many2one('x_bb_doctype', string="Kesselbuch Dokumenttyp ", tracking=True,
                                   ondelete='set null', )
    x_bb_document = fields.Many2one('x_bb_document', string="Kesselbuch Dokument ", tracking=True,
                                    ondelete='set null', )
    x_bill_of_material = fields.Many2one('mrp.bom', string="Stückliste ", ondelete='set null', )
    x_boiler_book_bb = fields.Many2one('x_boiler_book_bb', string="Kesselbuch ", tracking=True,
                                       ondelete='set null', )
    x_datas = fields.Binary(string="Datei-Inhalt (base64) (Dateianhang)",
                            related='x_attachment_id.datas', readonly=True, store=True)
    x_datasheet_product = fields.Char(string="Datenblatt Variante (Produktvariante)",
                                      related='x_product_product.x_datasheet_product',
                                      readonly=True, tracking=True, store=True, )
    x_datasheet_template = fields.Char(string="Datenblatt Vorlage (Produktvariante)",
                                       related='x_product_product.x_datasheet_template',
                                       readonly=True, tracking=True, store=True, )
    x_document_number = fields.Char(string="Dokumentennummer ", tracking=True)
    x_do_not_copy = fields.Boolean(string="Nicht kopieren ", default=False, tracking=True)
    x_instructions = fields.Html(string="Instruktionen ", )
    x_mimetype = fields.Char(string="Mime-Typ (Dateianhang)", related='x_attachment_id.mimetype',
                             readonly=True, tracking=True, store=True, )
    x_name = fields.Char(string="Name ", required=True, index=True)
    x_product_categ_id = fields.Many2one('product.category', string="Produktkategorie ",
                                         tracking=True, ondelete='set null', )
    x_product_image = fields.Binary(string="Produktbild")
    x_project_task = fields.Many2one('project.task', string="Aufgabe ", tracking=True,
                                     ondelete='set null', )
    x_share_customer = fields.Boolean(string="M. Kunde teilen ", default=False, tracking=True)
    x_type = fields.Selection([('url', 'URL'), ('binary', 'File')], related='x_attachment_id.type',
                              string="Typ (Dateianhang)", readonly=True, store=True, )
    x_valid_until = fields.Date(string="Gültig bis ")

    @api.depends('x_attachments_link')
    def _compute_attachments_link(self):
        for record in self:
            record['x_attachments_link'] = None
            if record.x_product_product:
                attachments = record.env['ir.attachment'].search([
                    ('res_model', '=', 'product.product'),
                    ('res_id', '=', record.x_product_product.id),
                    ('datas', '!=', False)
                ])

                for attachment in attachments:
                    record['x_attachments_link'] = [(4, attachment.id)]

                if record.x_product_product.product_tmpl_id:
                    attachments = record.env['ir.attachment'].search([
                        ('res_model', '=', 'product.template'),
                        ('res_id', '=', record.x_product_product.product_tmpl_id.id),
                        ('datas', '!=', False)
                    ])

                    for attachment in attachments:
                        record['x_attachments_link'] = [(4, attachment.id)]

    def action_open_preview(self):
        """Open document in form view popup with specific view"""
        self.ensure_one()
        view = self.env.ref("aerni_boiler_book.ir_ui_view_7070_4aaeb268")
        return {
            'name': 'Document',
            'res_model': 'x_bb_document',
            'res_id': self.id,
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'views': [(view.id, 'form')],
            'target': 'new',
        }

    @api.depends('x_attachment_uploads')
    def _compute_recent_attachment(self):
        for record in self:
            if record.x_attachment_uploads:
                # Sort by create_date to get the most recent
                record.x_attachment_id = record.x_attachment_uploads[-1].id
