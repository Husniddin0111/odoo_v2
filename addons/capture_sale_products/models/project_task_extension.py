# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
import logging
from odoo import fields as odoo_fields
from odoo.tools.safe_eval import safe_eval

_logger = logging.getLogger(__name__)


class ProjectTaskInherit(models.Model):
    _inherit = 'project.task'

    def action_beauftragen(self):
        # Create an activity for the Shop Floor Manager (Leiter Werkstatt) if not already created.
        self.ensure_one()
        role = self.env['x_roles'].search([('x_name', '=', 'Leiter Werkstatt')], limit=1)
        user = role.x_responsible.user_id if role and role.x_responsible else False
        if not user:
            _logger.warning("No responsible user found for Leiter Werkstatt.")
            return False

        model_id = self.env['ir.model'].search([('model', '=', 'project.task')], limit=1)
        if not model_id:
            _logger.error("Model project.task not found.")
            return False

        existing = self.env['mail.activity'].search([
            ('res_model_id', '=', model_id.id),
            ('res_id', '=', self.id),
            ('user_id', '=', user.id),
            ('summary', 'ilike', 'Manufacturing steps'),
        ], limit=1)
        if existing:
            _logger.info("Activity already exists, skipping creation.")
            return False

        self.env['mail.activity'].create({
            'res_model_id': model_id.id,
            'res_id': self.id,
            'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
            'summary': f'Manufacturing steps for {self.display_name}',
            'note': f'Please define routing steps for task {self.display_name}',
            'user_id': user.id,
            'date_deadline': odoo_fields.Date.context_today(self),
        })
        return True

    def action_open_cad_import_records(self):
        # Open imported CAD capture.product records linked to this task
        self.ensure_one()
        try:
            action = self.env.ref('capture_sale_products.action_capture_product_cad_import').read()[0]
            action['domain'] = [('z_task_id', '=', self.id)]
            return action
        except Exception:
            return {
                'type': 'ir.actions.act_window',
                'name': _('CAD Imports'),
                'res_model': 'capture.product',
                'view_mode': 'tree,form',
                'domain': [('z_task_id', '=', self.id), ('z_is_subassembly', '=', False)],
                'target': 'current',
            }

    def action_open_all_capture_positions(self):
        # Open a list (preview) of ALL capture.product.items
        # that belong to capture.product records linked to this task.
        self.ensure_one()

        captures = self.z_capture_product_ids
        if not captures:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('No Capture Products'),
                    'message': _('No capture.product records are linked to this task.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }

        action = self.env.ref(
            'capture_sale_products.capture_product_items_action'
        ).read()[0]

        action['domain'] = [
            ('z_capture_product_id.z_task_id', '=', self.id)
        ]

        action['context'] = {}
    
        return action
    
    def action_open_capture_products(self):
        self.ensure_one()

        Capture = self.env['capture.product']

        captures = Capture.search([('z_task_id', '=', self.id)])

        if not captures:
            action = self.env.ref('capture_sale_products.action_capture_product').read()[0]
            action['domain'] = [('z_task_id', '=', self.id)]
            action['context'] = {
                'default_z_task_id': self.id,
                'default_z_partner_id': (self.partner_id.id if self.partner_id else False),
            }
            return action

        if len(captures) == 1:
            cap = captures[0]
            action = self.env.ref('capture_sale_products.action_capture_product').read()[0]
            form_view = self.env.ref('capture_sale_products.capture_product_form_view')
            action.update({
                'res_id': cap.id,
                'view_mode': 'form',
                'views': [(form_view.id, 'form')],
                'context': {
                    'default_z_task_id': self.id,
                    'default_z_partner_id': (self.partner_id.id if self.partner_id else False),
                }
            })
            return action

        action = self.env.ref('capture_sale_products.action_capture_product').read()[0]
        action['domain'] = [('z_task_id', '=', self.id)]
        action['context'] = {
            'default_z_task_id': self.id,
            'default_z_partner_id': (self.partner_id.id if self.partner_id else False),
        }
        return action
