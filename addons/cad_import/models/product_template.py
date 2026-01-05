from odoo import models, fields, api

class ProductTemplate(models.Model):
    _inherit = "product.template"
    
    x_studio_anhnge_versenden = fields.Boolean(string="Anhänge versenden", help="Soll bei Bestellungen ein Link zu den Anhängen an Lieferanten mitgesendet werden?")
    x_studio_zeichnungsnummer = fields.Char("Zeichnungsnummer", index=True)
    
    # Add back the field that the view expects (but make it computed)
    x_studio_attachments = fields.One2many('ir.attachment', 'res_id', string="Anhänge", 
                                          domain=[('res_model', '=', 'product.template')],
                                          compute='_compute_attachments', store=False)
    
    @api.depends()
    def _compute_attachments(self):
        """Compute attachments for the view that expects this field"""
        for record in self:
            # This field is only for view compatibility - actual attachments are handled via chatter
            record.x_studio_attachments = False