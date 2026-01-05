# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError


class WeldingCertificateTemplate(models.Model):
    _name = 'z_welding.certificate.template'
    _description = 'Schweisserprüfung Vorlage'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True, tracking=True)
    z_welding_procedure_specification_id = fields.Many2one('z_welding.procedure.specification', string='Schweissanweisung (WPS)', tracking=True)
    z_welding_procedure_id = fields.Many2one('z_welding.procedure', string='Schweissverfahren', tracking=True)
    z_welding_product_form_id = fields.Many2one('z_welding.product.form', string='Produktform', tracking=True)
    z_group_ids = fields.Many2many('z_welding.feasibility.group', relation='z_cert_template_group_rel', string='Gruppe', tracking=True)
    z_welding_joint_type_ids = fields.Many2many('z_welding.joint.type', relation='z_cert_template_joint_type_rel', string='Nahtart', tracking=True)
    z_diameter_tested = fields.Float(string='Durchmesser getestet (mm)', tracking=True)
    z_width_tested = fields.Float(string='Dicke getestet (mm)', tracking=True)
    z_diameter_applicable_min = fields.Float(string='Durchmesser Geltungsbereich min (mm)', tracking=True)
    z_diameter_applicable_max = fields.Float(string='Durchmesser Geltungsbereich max (mm)', tracking=True)
    z_width_applicable_min = fields.Float(string='Dicke Geltungsbereich min (mm)', tracking=True)
    z_width_applicable_max = fields.Float(string='Dicke Geltungsbereich max (mm)', tracking=True)


class WeldingCertificateEmployee(models.Model):
    _name = 'z_welding.certificate.employee'
    _description = 'Schweisserprüfung'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'z_date desc, id desc'

    name = fields.Char(string='Name', required=True, tracking=True)
    z_hr_employee_id = fields.Many2one('hr.employee', string='Mitarbeiter', tracking=True)
    z_analytic_account_id = fields.Many2one('account.analytic.account', string='Kostenstelle', tracking=True)
    z_date = fields.Date(string='Datum', default=fields.Date.context_today, tracking=True)
    z_welding_certificate_template_id = fields.Many2one('z_welding.certificate.template', string='Schweisserprüfung Vorlage', tracking=True)
    z_last_signed_on = fields.Date(string='Zuletzt unterzeichnet am', tracking=True)
    z_last_signed_by = fields.Many2one('res.partner', string='Zuletzt unterzeichnet von', tracking=True)

    @api.model
    def create(self, vals):
        if 'name' not in vals or not vals['name']:
            vals['name'] = self.env['ir.sequence'].next_by_code('z_welding.certificate.employee') or 'New'
        return super().create(vals)

    def action_mass_sign(self):
        """Action to sign up to 20 certificate records"""
        # This method can be called from a wizard or action
        # It will open a wizard for mass signing
        return {
            'name': 'Schweisserprüfungen unterzeichnen',
            'type': 'ir.actions.act_window',
            'res_model': 'z_welding.certificate.signing.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_certificate_ids': [(6, 0, self.ids[:20])]
            }
        }


class WeldingWorkSample(models.Model):
    _name = 'z_welding.work.sample'
    _description = 'Arbeitsproben (Schweissen)'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True, tracking=True)
    z_attachment = fields.Binary(string='Anhang')


class WeldingSigning(models.Model):
    _name = 'z_welding.signing'
    _description = 'Welding Certificate Signing'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'z_signed_on desc, id desc'

    name = fields.Char(string='Name', required=True, tracking=True)
    z_certificate_employee_id = fields.Many2one('z_welding.certificate.employee', string='Schweisserprüfung', required=True, tracking=True)
    z_signed_on = fields.Date(string='Unterzeichnet am', required=True, default=fields.Date.context_today, tracking=True)
    z_signed_by = fields.Many2one('res.partner', string='Unterzeichnet von', required=True, tracking=True)

    @api.model
    def create(self, vals):
        if 'name' not in vals or not vals['name']:
            vals['name'] = f"Unterzeichnung {vals.get('z_signed_on', 'New')}"
        
        # Update the certificate employee with the latest signing info
        if 'z_certificate_employee_id' in vals:
            certificate = self.env['z_welding.certificate.employee'].browse(vals['z_certificate_employee_id'])
            certificate.write({
                'z_last_signed_on': vals.get('z_signed_on'),
                'z_last_signed_by': vals.get('z_signed_by')
            })
        
        return super().create(vals)

    def unlink(self):
        # Before deleting, update certificate employees with the newest remaining signing
        for signing in self:
            certificate = signing.z_certificate_employee_id
            # Find the newest remaining signing for this certificate
            remaining_signings = self.search([
                ('z_certificate_employee_id', '=', certificate.id),
                ('id', '!=', signing.id)
            ], order='z_signed_on desc', limit=1)
            
            if remaining_signings:
                # Update with the newest remaining signing
                certificate.write({
                    'z_last_signed_on': remaining_signings.z_signed_on,
                    'z_last_signed_by': remaining_signings.z_signed_by.id
                })
            else:
                # No more signings, clear the fields
                certificate.write({
                    'z_last_signed_on': False,
                    'z_last_signed_by': False
                })
        
        return super().unlink()


class WeldingCertificateMassSigningWizard(models.TransientModel):
    _name = 'z_welding.certificate.signing.wizard'
    _description = 'Mass Signing Wizard for Welding Certificates'

    certificate_ids = fields.Many2many('z_welding.certificate.employee', 
                                     relation='z_cert_signing_wizard_rel',
                                     string='Zertifikate zum Unterzeichnen')
    z_signed_by = fields.Many2one('res.partner', string='Unterzeichnet von', required=True)
    z_signed_on = fields.Date(string='Unterzeichnet am', required=True, default=fields.Date.context_today)

    def action_sign_certificates(self):
        """Sign all selected certificates"""
        if len(self.certificate_ids) > 20:
            raise UserError("Sie können maximal 20 Zertifikate auf einmal unterzeichnen.")
        
        # Create signing records for each certificate
        for certificate in self.certificate_ids:
            self.env['z_welding.signing'].create({
                'z_certificate_employee_id': certificate.id,
                'z_signed_on': self.z_signed_on,
                'z_signed_by': self.z_signed_by.id,
            })
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Erfolgreich',
                'message': f'{len(self.certificate_ids)} Zertifikate wurden erfolgreich unterzeichnet.',
                'type': 'success',
                'sticky': False,
            }
        }
