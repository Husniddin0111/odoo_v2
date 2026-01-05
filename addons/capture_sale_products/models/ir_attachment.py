# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import UserError
import mimetypes

class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    z_task_id = fields.Many2one(
        'project.task',
        string='Aufgabe',
        help='Related project task - belongs to project_task_zip_extractor module'
    )

    z_attachment_type = fields.Selection([
        ('inquiry', _('Inquiry')),
        ('drawing', _('Drawing')),
        ('specification', _('Specification')),
        ('order', _('Order')),
        ('bom', _('Bill of Materials')),
    ], string=_('Type'), help='Type of attachment - belongs to project_task_zip_extractor module')

    z_attachment_file_type = fields.Selection([
        ('pdf', _('PDF Document')),
        ('image', _('Image')),
        ('doc', _('Word Document')),
        ('other', _('Other')),
    ], string=_('Attachment Type'))

    # file = fields.Binary(string="File")

    z_capture_state = fields.Selection([
        ('none', _('None')),
        ('new', _('New')),
        ('in_progress', _('In Progress')),
        ('done', _('Parsing Done')),
        ('target_created', _('Target Created')),
        ('cancel', _('Cancelled')),
    ], string=_('Capture State'), default='none')

    z_active_for_capture = fields.Boolean(
        string=_('Active for capture'),
        default=True,
        help=_('If disabled, this attachment will be ignored during capture.')
    )

    # def action_beauftragen(self):
    #     self.ensure_one()

    #     if not self.z_task_id:
    #         raise UserError(_("Kein Task zugeordnet."))

    #     if not self.z_attachment_type:
    #         raise UserError(_("Bitte Dokumenttyp setzen."))

    #     if self.z_capture_state not in ('none', 'new'):
    #         raise UserError(_("Dieses Dokument wurde bereits beauftragt."))

    #     task = self.z_task_id

    #     # 1 Capture yaratish
    #     capture = task._create_capture_from_attachment(self)

    #     # 3 Capture form ochiladi (1 ta capture)
    #     action = self.env.ref(
    #         'capture_sale_products.action_capture_product'
    #     ).read()[0]

    #     form_view = self.env.ref(
    #         'capture_sale_products.capture_product_form_view'
    #     )

    #     action.update({
    #         'res_id': capture.id,
    #         'view_mode': 'form',
    #         'views': [(form_view.id, 'form')],
    #         'target': 'current',
    #         'context': {
    #             'default_z_task_id': task.id,
    #             'default_z_partner_id': task.partner_id.id,
    #         }
    #     })
    #     return action

    # def action_open_capture_product(self):
    #     self.ensure_one()

    #     Capture = self.env['capture.product']
    #     capture = Capture.search(
    #         [('z_attachment_id', '=', self.id)],
    #         limit=1
    #     )

    #     if not capture:
    #         raise UserError(_("Für diesen Anhang wurde noch keine Erfassung erstellt."))
    #     action = self.env.ref(
    #         'capture_sale_products.action_capture_product'
    #     ).read()[0]
    #     form_view = self.env.ref(
    #         'capture_sale_products.capture_product_form_view'
    #     )

    #     action.update({
    #         'res_id': capture.id,
    #         'view_mode': 'form',
    #         'views': [(form_view.id, 'form')],
    #         'target': 'current',
    #         'context': {
    #             'default_z_task_id': capture.z_task_id.id if capture.z_task_id else False,
    #             'default_z_partner_id': capture.z_partner_id.id if capture.z_partner_id else False,
    #         }
    #     })
    #     return action
        
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            # 1) task ↔ attachment link
            if vals.get('z_task_id') and not vals.get('res_model'):
                vals['res_model'] = 'project.task'
                vals['res_id'] = int(vals['z_task_id'])

            elif vals.get('res_model') == 'project.task' and vals.get('res_id') and not vals.get('z_task_id'):
                vals['z_task_id'] = vals['res_id']

            # 2) detect file type
            if vals.get('datas_fname'):
                mime, _ = mimetypes.guess_type(vals['datas_fname'])
                if mime and 'pdf' in mime:
                    vals['z_attachment_file_type'] = 'pdf'
                elif mime and 'image' in mime:
                    vals['z_attachment_file_type'] = 'image'
                elif mime and 'word' in mime:
                    vals['z_attachment_file_type'] = 'doc'
                else:
                    vals['z_attachment_file_type'] = 'other'

                # 3) auto detect attachment type by filename
                if not vals.get('z_attachment_type'):
                    fname = vals['datas_fname'].lower()
                    if 'bestell' in fname or 'auftrag' in fname or 'order' in fname:
                        vals['z_attachment_type'] = 'order'
                    elif 'stück' in fname or 'stueck' in fname or 'stückliste' in fname or 'bom' in fname:
                        vals['z_attachment_type'] = 'bom'

        records = super(IrAttachment, self).create(vals_list)
        return records
    
    def write(self, vals):
        # Maintain link to project.task
        # case 1: z_task_id given but no res_model
        if vals.get('z_task_id') and not (vals.get('res_model') and vals.get('res_id')):
            vals['res_model'] = 'project.task'
            vals['res_id'] = int(vals['z_task_id'])

        # case 2: res_model/res_id given but no z_task_id
        elif vals.get('res_model') == 'project.task' and vals.get('res_id') and not vals.get('z_task_id'):
            vals['z_task_id'] = vals['res_id']

        if vals.get('datas_fname'):
            mime, _ = mimetypes.guess_type(vals['datas_fname'])
            if mime and 'pdf' in mime:
                vals['z_attachment_file_type'] = 'pdf'
            elif mime and 'image' in mime:
                vals['z_attachment_file_type'] = 'image'
            elif mime and 'word' in mime:
                vals['z_attachment_file_type'] = 'doc'
            else:
                vals['z_attachment_file_type'] = 'other'

        return super(IrAttachment, self).write(vals)

    def action_get(self):
        # Download attachment
        self.ensure_one()
        if self.type == 'url':
            return {
                'type': 'ir.actions.act_url',
                'url': self.url,
                'target': 'new',
            }
        else:
            return {
                'type': 'ir.actions.act_url',
                'url': '/web/content/{}/{}'.format(self.id, self.name),
                'target': 'new',
            }

