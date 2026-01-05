from odoo import models, fields, api


class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    x_product_template = fields.Many2one(
        'product.template',
        string='Product Template'
    )
    x_product = fields.Many2one(
        'product.product',
        string='Product Product'
    )
    variant_ids = fields.Many2many(
        'product.product',
        'ir_attachment_product_rel',
        'attachment_id',
        'product_id',
        string='Variants'
    )
    x_valid_until = fields.Date(string='Valid Until')

    x_doc_type = fields.Many2one('x_bb_doctype', string='Type')

    def action_preview_attachment(self):
        self.ensure_one()
        return {
            'name': f"Preview - {self.name}",
            'type': 'ir.actions.act_window',
            'res_model': 'ir.attachment',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',   # popup modal
            'views': [(self.env.ref('custom_ir_attachment.view_attachment_pdf_preview').id, 'form')],
            'context': {'create': False, 'edit': False}
        }

    @api.model_create_multi
    def create(self, vals_list):
        attachments = super().create(vals_list)
        for attachment, vals in zip(attachments, vals_list):
            if not vals.get('res_model'):
                res_model = self.env.context.get('params',{}).get('model')
                if res_model:
                    attachment.res_model = res_model
                    variant_cmds = vals.get('variant_ids', [])
                    variant_ids = variant_cmds[0]
                    if variant_ids:
                        attachment.res_id = variant_ids[1]
                else :
                    if vals.get('x_product_template'):
                        attachment.res_id = vals.get('x_product_template')
                        attachment.res_model = 'product.template'

        return attachments


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # All attachments linked to this template
    attachment_ids = fields.One2many(
        'ir.attachment',
        'x_product_template',
        string='Attachments',
    )


class ProductProduct(models.Model):
    _inherit = 'product.product'

    variant_attachment_ids = fields.Many2many(
        "ir.attachment",
        compute="_compute_variant_attachment_ids",
        inverse="_inverse_variant_attachment_ids",
        string="Attachments",
        store=True,
        context={'default_x_product_template': False},
    )

    @api.depends("product_tmpl_id.attachment_ids.variant_ids")
    def _compute_variant_attachment_ids(self):
        """Show only template attachments relevant for this variant"""
        for product in self:
            template_attachments = product.product_tmpl_id.attachment_ids
            product.variant_attachment_ids = template_attachments.filtered(
                lambda att: not att.variant_ids or product in att.variant_ids
            )

    def _inverse_variant_attachment_ids(self):
        """Sync attachments added/removed from product.product back to template + variant"""
        for product in self:
            # Add or update attachments
            for attachment in product.variant_attachment_ids:
                # Always link the attachment to the template
                if not attachment.x_product_template:
                    attachment.x_product_template = product.product_tmpl_id
                # Ensure the product is in the attachment's variant_ids
                if product not in attachment.variant_ids and attachment.variant_ids:
                    attachment.variant_ids = [(4, product.id)]
            # Remove unselected attachments (unlink variant and template)
            template_attachments = product.product_tmpl_id.attachment_ids
            to_unlink = template_attachments - product.variant_attachment_ids
            for attachment in to_unlink:
                # Remove the product from variant_ids
                if product in list(attachment.variant_ids):
                    attachment.variant_ids = [(3, product.id)]
                if not attachment.variant_ids:
                    # If no variants left, remove the template link too
                    attachment.x_product_template = False
