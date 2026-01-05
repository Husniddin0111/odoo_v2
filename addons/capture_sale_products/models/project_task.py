# -*- coding: utf-8 -*-
import base64
import json
import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from ..utils.network_client import NetworkClient

_logger = logging.getLogger(__name__)


class ProjectTask(models.Model):
    _inherit = 'project.task'

    x_sale_order_id = fields.Many2one('sale.order', string='Sales Order') 
    x_components_prepared = fields.Datetime(string="Components Prepared") 
    x_mrp_production = fields.Many2one('mrp.production', string="MRP Production")

    z_structured_attachment_ids = fields.One2many(
        'ir.attachment',
        'res_id',
        domain=[('res_model', '=', 'project.task')],
        string="Structured Attachments"
    )

    z_attachments = fields.One2many(
        comodel_name='ir.attachment',
        inverse_name='z_task_id',
        string='Anhänge',
        help='Attachments related to this task'
    )

    z_parseur_document_id = fields.Char(
        string='Parseur Document ID',
        help='Document ID returned by Parseur API'
    )

    z_parseur_response_data = fields.Text(
        string='Parseur Response Data',
        readonly=True
    )
    
    z_last_capture_product_id = fields.Many2one(
        'capture.product', string='Letzte Produkterfassung', readonly=True
    )

    z_capture_product_count = fields.Integer(
        string='Capture Count', compute='_compute_capture_product_count'
    )

    z_manufacture_step_ids = fields.One2many(
        'capture.manufacture.step',
        'z_task_id',
        string="Manufacturing Steps"
    )

    z_capture_product_ids = fields.One2many(
        'capture.product',
        'z_task_id',
        string='Capture Products'
    )

    def _compute_capture_product_count(self):
        for task in self:
            task.z_capture_product_count = self.env['capture.product'].search_count([('z_task_id', '=', task.id)])

    def _pick_first_pdf_attachment(self):
        self.ensure_one()
        atts = self.env['ir.attachment'].search([
            '|',
            ('z_task_id', '=', self.id),
            '&', ('res_model', '=', 'project.task'), ('res_id', '=', self.id),
            ('type', '=', 'binary'),
        ], order='create_date asc')

        # choose PDF
        for att in atts:
            mt = (att.mimetype or '').lower()
            nm = (att.name or '').lower()
            if mt == 'application/pdf' or nm.endswith('.pdf'):
                return att
        return False

    def action_submit_and_fetch_parseur(self):
        self.ensure_one()

        if not self.partner_id:
            raise UserError(_("Bitte wählen Sie einen Kunden für die Aufgabe aus, bevor Sie fortfahren."))

        attachments = self.z_attachments.filtered(
            lambda a: a.z_capture_state in ('none', 'new') and a.z_active_for_capture
        )
        if not attachments:
            raise UserError(_("Kein gültiger Anhang für Beauftragen gefunden."))
        
        no_type = attachments.filtered(lambda a: not a.z_attachment_type)
        if no_type:
            raise UserError(
                _("Bitte weisen Sie allen Anhängen zuerst einen Dokumenttyp zu, "
                "bevor Sie die Digitalisierung beauftragen.")
            )

        bom_attachments = attachments.filtered(lambda a: a.z_attachment_type == 'bom')
        if not bom_attachments:
            raise UserError(
                _("Kein Stücklisten-Dokument (BOM) vorhanden. "
                "BOM-Digitalisierung kann nicht beauftragt werden.")
            )

        client = NetworkClient()
        created_capture_products = []

        for attachment in attachments:
            if not attachment.datas:
                _logger.warning("Attachment %s has no data, skipping.", attachment.id)
                continue

            attachment_data = base64.b64decode(attachment.datas)
            filename = attachment.name
            mimetype = attachment.mimetype or 'application/pdf'

            params = {
                'z_task_id': self.id,
                'task_name': self.name,
                'partner_name': self.partner_id.name if self.partner_id else '',
            }

            document_id = client.upload_document_to_parseur(
                attachment_data, filename, mimetype, params
            )

            result_data = client.poll_parseur_document(document_id)

            positionen = (
                result_data.get('Positionen')
                or result_data.get('positions')
                or result_data.get('items')
                or result_data.get('line_items')
            )

            if not positionen:
                raise UserError(
                    _("No Positionen/Items found in parsed result for attachment %s.") % (attachment.name,)
                )

            CaptureProduct = self.env['capture.product']
            capture_vals = {
                'z_partner_id': self.partner_id.id,
                'z_company_id': self.company_id.id if hasattr(self, 'company_id') else self.env.company.id,
                'z_attachment_id': attachment.id,
                'z_attachment_datas': attachment.datas,
                'z_attachment_filename': attachment.name,
                'z_name': f"{attachment.name} – Capture",
                'z_task_id': self.id,
                'z_state': 'in_progress',
                'z_parseur_document_id': document_id,
            }
            capture = CaptureProduct.create(capture_vals)

            created, updated, deleted = capture._sync_positionen_data(capture, positionen)

            if created or updated:
                capture.z_state = 'done'
                _logger.info(
                    "Sync result for capture %s (from task %s / attachment %s): created=%s, updated=%s, deleted=%s",
                    capture.id, self.id, attachment.id, created, updated, deleted
                )
            else:
                raise UserError(
                    _("Parsed data received but no items were created or updated for attachment %s.") % (attachment.name,)
                )

            capture.z_parseur_response_data = json.dumps(result_data, indent=2, ensure_ascii=False)

            try:
                attachment.z_capture_state = 'in_progress'
            except Exception:
                _logger.exception("Failed to update z_capture_state for attachment %s", attachment.id)

            created_capture_products.append(capture.id)

        if not created_capture_products:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Info'),
                    'message': _('Keine Capture Produkte erstellt.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }

        action_ref = self.env.ref('capture_sale_products.action_capture_product', raise_if_not_found=False)
        menu_ref = self.env.ref('capture_sale_products.menu_capture_product', raise_if_not_found=False)
        tree_view = self.env.ref('capture_sale_products.capture_product_tree_view', raise_if_not_found=False)
        form_view = self.env.ref('capture_sale_products.capture_product_form_view', raise_if_not_found=False)

        if len(created_capture_products) == 1:
            capture_id = created_capture_products[0]
            if action_ref:
                action = action_ref.read()[0]
                action.update({
                    'type': 'ir.actions.act_window',
                    'res_model': 'capture.product',
                    'res_id': capture_id,
                    'view_mode': 'form',
                    'context': {
                        'default_z_task_id': self.id,
                        'default_z_partner_id': self.partner_id.id if self.partner_id else False,
                    },
                    'target': 'current',
                })
                if form_view:
                    action['views'] = [(form_view.id, 'form')]
                    action['view_id'] = form_view.id
                if menu_ref:
                    action['menu_id'] = menu_ref.id
                return action
            else:
                res = {
                    'type': 'ir.actions.act_window',
                    'res_model': 'capture.product',
                    'view_mode': 'form',
                    'res_id': capture_id,
                    'target': 'current',
                    'context': {
                        'default_z_task_id': self.id,
                        'default_z_partner_id': self.partner_id.id if self.partner_id else False,
                    },
                }
                if form_view:
                    res['views'] = [(form_view.id, 'form')]
                    res['view_id'] = form_view.id
                if menu_ref:
                    res['menu_id'] = menu_ref.id
                return res

        if action_ref:
            action = action_ref.read()[0]
            action['domain'] = [('id', 'in', created_capture_products)]
            action['context'] = {
                'default_z_task_id': self.id,
                'default_z_partner_id': self.partner_id.id if self.partner_id else False,
            }
            if menu_ref:
                action['menu_id'] = menu_ref.id
            views = []
            if tree_view:
                views.append((tree_view.id, 'tree'))
            if form_view:
                views.append((form_view.id, 'form'))
            if views:
                action['views'] = views
            return action
        else:
            res = {
                'type': 'ir.actions.act_window',
                'res_model': 'capture.product',
                'view_mode': 'tree,form',
                'domain': [('id', 'in', created_capture_products)],
                'context': {
                    'default_z_task_id': self.id,
                    'default_z_partner_id': self.partner_id.id if self.partner_id else False,
                },
                'target': 'current',
            }
            views = []
            if tree_view:
                views.append((tree_view.id, 'tree'))
            if form_view:
                views.append((form_view.id, 'form'))
            if views:
                res['views'] = views
            if menu_ref:
                res['menu_id'] = menu_ref.id
            return res
    
    def action_view_capture_products(self):
        # Open the Capture Products list filtered to this task.
        # If the module action 'capture_sale_products.action_capture_product' exists, use it and just set the domain.
        # Fallback to a basic act_window dict if the external action is missing.
        
        self.ensure_one()
        # Try to use module action if available (keeps the existing menu placement & views)
        try:
            action = self.env.ref('capture_sale_products.action_capture_product').read()[0]
            # restrict to this task's capture products
            action['domain'] = [('z_task_id', '=', self.id)]
            # pass context defaults (optional)
            if 'context' in action and isinstance(action['context'], dict):
                action['context'].update({'default_z_task_id': self.id, 'default_z_partner_id': self.partner_id.id if self.partner_id else False})
            else:
                action['context'] = {'default_z_task_id': self.id, 'default_z_partner_id': self.partner_id.id if self.partner_id else False}
            return action
        except Exception:
            # fallback direct action if module action missing
            return {
                'name': 'Capture Produkte',
                'type': 'ir.actions.act_window',
                'res_model': 'capture.product',
                'view_mode': 'tree,form',
                'domain': [('z_task_id', '=', self.id)],
                'context': {'default_z_task_id': self.id, 'default_z_partner_id': self.partner_id.id if self.partner_id else False},
                'target': 'current',
            }

    def action_beauftragen(self):
        self.ensure_one()

        existing = self.env['mail.activity'].search([
            ('res_model', '=', self._name),
            ('res_id', '=', self.id),
            ('summary', 'ilike', 'Beauftragung')
        ], limit=1)
        if existing:
                _logger.info("Activity already exists, skipping creation.")
                return

        role = self.env['x_roles'].search([('x_name', '=', 'Leiter Werkstatt')], limit=1)
        user = role.x_responsible.user_id if role and role.x_responsible else False

        if user:
            model_id = self.env['ir.model'].search([('model', '=', self._name)], limit=1)
            if model_id:
                self.env['mail.activity'].create({
                    'res_model_id': model_id.id,
                    'res_id': self.id,
                    'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                    'summary': f'Beauftragung für Aufgabe {self.display_name}',
                    'note': f'Die Aufgabe {self.display_name} muss beauftragt werden.',
                    'user_id': user.id,
                    'date_deadline': fields.Date.context_today(self),
                })
