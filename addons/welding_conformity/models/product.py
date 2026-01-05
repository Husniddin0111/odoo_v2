# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api

_logger = logging.getLogger(__name__)


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    z_welding_feasibility_status = fields.Selection([
        ('beauftragt', 'Beauftragt'),
        ('erledigt', 'Erledigt')
    ], string='Machbarkeitsprüfung Status', tracking=True)

    def write(self, vals):
        """Override write to handle status changes after record creation"""
        result = super().write(vals)
        
        # Don't create feasibility records for template changes
        # Let the ProductProduct class handle this for specific variants
        
        return result

    def _create_feasibility_record(self, product_variant):
        """Helper method to create feasibility record and mail activity"""
        if self.env['z_welding.feasibility'].search_count([('z_product_id', '=', product_variant.id)]):
            _logger.info("Feasibility already exists for %s", product_variant.display_name)
            return

        with self.env.cr.savepoint():
            feasibility = self.env['z_welding.feasibility'].create({
                'z_product_id': product_variant.id,
                'z_drawing_number': getattr(product_variant, 'z_drawing_number', False),
                'z_index_number': getattr(product_variant, 'z_index_number', False),
            })

            role = self.env['x_roles'].search([('x_name', '=', 'Leiter Werkstatt')], limit=1)
            user = role.x_responsible.user_id if role and role.x_responsible else False
            if user:
                # Get the model ID for z_welding.feasibility
                model_id = self.env['ir.model'].search([('model', '=', 'z_welding.feasibility')], limit=1)
                if model_id:
                    self.env['mail.activity'].create({
                        'res_model_id': model_id.id,
                        'res_id': feasibility.id,
                        'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                        'summary': f'Machbarkeitsprüfung für Produkt {self.display_name}',
                        'note': f'Eine neue Machbarkeitsprüfung wurde für das Produkt {self.display_name} erstellt.',
                        'user_id': user.id,
                        'date_deadline': fields.Date.context_today(self),
                    })
                    _logger.info('Created feasibility record and mail activity for %s', product_variant.display_name)


class ProductProduct(models.Model):
    _inherit = 'product.product'

    def write(self, vals):
        """Override write to handle status changes after record creation for product variants"""
        result = super().write(vals)
        
        if 'z_welding_feasibility_status' in vals and vals['z_welding_feasibility_status'] == 'beauftragt':
            for record in self:
                # Create feasibility record only for this specific product variant
                record.product_tmpl_id._create_feasibility_record(record)
                _logger.info('Processed feasibility status change for product variant %s', record.display_name)
        
        return result
