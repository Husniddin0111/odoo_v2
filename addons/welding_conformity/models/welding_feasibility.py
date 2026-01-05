# -*- coding: utf-8 -*-

from odoo import models, fields, api


class WeldingFeasibility(models.Model):
    _name = 'z_welding.feasibility'
    _description = 'Machbarkeitsprüfung (Schweissen)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'z_date desc, id desc'

    name = fields.Char(string='Name', compute='_compute_name', store=True, readonly=True, tracking=True)
    z_sale_order_id = fields.Many2one('sale.order', string='Verkaufsauftrag', tracking=True)
    z_product_id = fields.Many2one('product.product', string='Produkt', tracking=True)
    z_welding_product_form_id = fields.Many2one('z_welding.product.form', string='Produktform', tracking=True)
    z_drawing_number = fields.Char(string='Zeichnungsnummer', tracking=True)
    z_index_number = fields.Char(string='Index', tracking=True)
    z_procedure_parameter_ids = fields.One2many('z_welding.feasibility.procedure_parameter', 
                                               'z_feasibility_id',
                                               string='Verfahrensparameter', tracking=True)
    z_welding_norm_id = fields.Many2one('z_welding.norm', string='Normenbezug', tracking=True)
    z_welding_inspection_classification_id = fields.Many2one('z_welding.inspection.classification', string='Klassifikationsstufe', tracking=True)
    z_welding_construction_type_id = fields.Many2one('z_welding.construction.type', string='Prüfklasse', tracking=True)
    z_welding_joint_quality_id = fields.Many2one('z_welding.joint.quality', string='Schweissnahtgüteklasse', tracking=True)
    z_welding_quality_level_iso5817_id = fields.Many2one('z_welding.quality.level.iso5817', string='Bewertungsgruppe EN ISO 5817', tracking=True)
    z_welding_ped_category_id = fields.Many2one('z_welding.ped.category', string='DGRL Kategorie', tracking=True)
    z_with_conformity = fields.Selection([('yes', 'Ja'), ('no', 'Nein')], string='mit Abnahme', tracking=True)
    z_conformity_confirmed_by_id = fields.Many2one('res.partner', string='Abnahme durch', tracking=True)
    z_welding_testing_ids = fields.One2many('z_welding.feasibility.testing', 'z_feasibility_id', string='Prüfverfahren')
    z_extra_costs = fields.Selection([('yes', 'Ja'), ('no', 'Nein')], string='zusätzliche Kosten', tracking=True)
    z_is_immediately_producible = fields.Selection([('yes', 'Ja'), ('no', 'Nein')], string='sofort herstellbar', tracking=True)
    z_extra_effort_required = fields.Selection([('yes', 'Ja'), ('no', 'Nein')], string='herstellbar mit Mehraufwand', tracking=True)
    z_extra_effort_duration_hours = fields.Float(string='benötigter zusätzlicher Zeitaufwand (h)', tracking=True)
    z_extra_effort_costs = fields.Float(string='zusätzliche Kosten ca. (CHF)', tracking=True)
    z_notes = fields.Html(string='Bemerkungen und Notizen')
    z_done_by_id = fields.Many2one('res.partner', string='Durchgeführt von', tracking=True)
    z_approved_by_id = fields.Many2one('res.partner', string='Freigaben durch', tracking=True)
    z_done_by_role = fields.Char(string='Rolle Durchgeführt von', tracking=True)
    z_approved_by_role = fields.Char(string='Rolle Freigaben durch', tracking=True)
    z_date = fields.Date(string='Datum', default=fields.Date.context_today, tracking=True)
    z_version = fields.Char(string='Version', tracking=True)
    
    # Signature fields for "Durchgeführt von"
    z_signature_performed_by = fields.Binary(string='Unterschrift Durchgeführt von')
    z_signature_performed_by_date = fields.Datetime(string='Unterschriftsdatum Durchgeführt von', tracking=True)
    z_signature_performed_by_user_id = fields.Many2one('res.users', string='Unterschrieben von (User)', tracking=True)

    @api.depends('z_sale_order_id', 'z_version', 'z_drawing_number', 'z_index_number')
    def _compute_name(self):
        for record in self:
            if record.z_sale_order_id and record.z_sale_order_id.name:
                base_name = f"Machbarkeitsprüfung {record.z_sale_order_id.name}"
            else:
                base_name = "Machbarkeitsprüfung"
            
            if record.z_version:
                name_with_version = f"{base_name} v{record.z_version}"
            else:
                name_with_version = base_name
            
            # Add drawing number and index number after "/" only if drawing number is filled
            if record.z_drawing_number:
                additional_info = [record.z_drawing_number]
                if record.z_index_number:
                    additional_info.append(f"({record.z_index_number})")
                record.name = f"{name_with_version} / {' '.join(additional_info)}"
            else:
                record.name = name_with_version

    @api.onchange('z_welding_norm_id')
    def _onchange_welding_norm_id(self):
        """Load classification values from norm classification when norm is selected"""
        if self.z_welding_norm_id:
            norm_classification = self.env['z_welding.norm.classification'].search([
                ('z_welding_norm_id', '=', self.z_welding_norm_id.id)
            ], limit=1)
            
            if norm_classification:
                self.z_welding_inspection_classification_id = norm_classification.z_welding_inspection_classification_id
                self.z_welding_construction_type_id = norm_classification.z_welding_construction_type_id
                self.z_welding_joint_quality_id = norm_classification.z_welding_joint_quality_id
                self.z_welding_quality_level_iso5817_id = norm_classification.z_welding_quality_level_iso5817_id
                self.z_welding_ped_category_id = norm_classification.z_welding_ped_category_id
            else:
                # Clear fields if no classification found
                self.z_welding_inspection_classification_id = False
                self.z_welding_construction_type_id = False
                self.z_welding_joint_quality_id = False
                self.z_welding_quality_level_iso5817_id = False
                self.z_welding_ped_category_id = False

    def action_set_signature_performed_by(self):
        """Set signature for "Durchgeführt von" - user must match the "Durchgeführt von" field"""
        # Check if user matches "Durchgeführt von"
        if not self.z_done_by_id:
            raise models.UserError('Bitte zuerst "Durchgeführt von" auswählen, bevor eine Unterschrift gesetzt werden kann.')
        
        if self.env.user.partner_id.id != self.z_done_by_id.id:
            raise models.UserError(f'Nur {self.z_done_by_id.name} kann diese Unterschrift setzen. Sie sind angemeldet als {self.env.user.partner_id.name}.')
        
        # Get or create user signature
        user_signature = self.env['x_user.signature'].search([('x_user', '=', self.env.user.id)], limit=1)
        if not user_signature:
            raise models.UserError('Sie haben noch keine Unterschrift hinterlegt. Bitte erstellen Sie zuerst eine Unterschrift in den Benutzereinstellungen.')
        
        # Set signature
        self.z_signature_performed_by = user_signature.x_signature
        self.z_signature_performed_by_date = fields.Datetime.now()
        self.z_signature_performed_by_user_id = self.env.user
        
        # Post message in German
        self.message_post(
            body=f"Unterschrift für 'Durchgeführt von' wurde von {self.env.user.partner_id.name} gesetzt.",
            message_type='notification'
        )
        
        # Return action to reload the form
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_change_signature_performed_by(self):
        """Change signature for "Durchgeführt von" - user must match the "Durchgeführt von" field"""
        # Check if user matches "Durchgeführt von"
        if not self.z_done_by_id:
            raise models.UserError('Bitte zuerst "Durchgeführt von" auswählen, bevor eine Unterschrift geändert werden kann.')
        
        if self.env.user.partner_id.id != self.z_done_by_id.id:
            raise models.UserError(f'Nur {self.z_done_by_id.name} kann diese Unterschrift ändern. Sie sind angemeldet als {self.env.user.partner_id.name}.')
        
        # Get user signature
        user_signature = self.env['x_user.signature'].search([('x_user', '=', self.env.user.id)], limit=1)
        if not user_signature:
            raise models.UserError('Sie haben noch keine Unterschrift hinterlegt. Bitte erstellen Sie zuerst eine Unterschrift in den Benutzereinstellungen.')
        
        # Update signature
        self.z_signature_performed_by = user_signature.x_signature
        self.z_signature_performed_by_date = fields.Datetime.now()
        self.z_signature_performed_by_user_id = self.env.user
        
        # Post message in German
        self.message_post(
            body=f"Unterschrift für 'Durchgeführt von' wurde von {self.env.user.partner_id.name} geändert.",
            message_type='notification'
        )
        
        # Return action to reload the form
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }
    
    @api.onchange('z_done_by_id')
    def _onchange_z_done_by_id(self):
        """Auto-fill role when Durchgeführt von is updated"""
        if self.z_done_by_id and hasattr(self.z_done_by_id, 'function'):
            self.z_done_by_role = self.z_done_by_id.function or ''
        else:
            self.z_done_by_role = ''
    
    @api.onchange('z_approved_by_id')
    def _onchange_z_approved_by_id(self):
        """Auto-fill role when Freigaben durch is updated"""
        if self.z_approved_by_id and hasattr(self.z_approved_by_id, 'function'):
            self.z_approved_by_role = self.z_approved_by_id.function or ''
        else:
            self.z_approved_by_role = ''


class WeldingFeasibilityProcedureParameterTemplate(models.Model):
    _name = 'z_welding.feasibility.procedure_parameter.template'
    _description = 'Machbarkeitsprüfung Verfahrensparameter Vorlage'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True, tracking=True)
    z_base_material_id = fields.Many2one('x_ipk_material', string='Grundwerkstoff', tracking=True)
    z_welding_procedure_id = fields.Many2one('z_welding.procedure', string='Schweissverfahren', tracking=True)
    z_group_ids = fields.Many2many('z_welding.feasibility.group', relation='z_template_group_rel', string='Gruppe', tracking=True)
    z_welding_joint_type_ids = fields.Many2many('z_welding.joint.type', relation='z_template_joint_type_rel', string='Nahtart', tracking=True)
    z_welding_filler_material_ids = fields.Many2many('z_welding.material.filler', relation='z_template_filler_rel', string='Schweisszusatz', tracking=True)
    z_welding_filler_material_purchase_ids = fields.Many2many('z_welding.material.filler.purchase', relation='z_template_filler_purchase_rel', string='Schweisszusatz Einkauf', tracking=True)
    z_welding_certificate_template_ids = fields.Many2many('z_welding.certificate.template', relation='z_template_cert_template_rel', string='Schweisserprüfung (SP)', tracking=True)
    z_welding_procedure_qualification_id = fields.Many2one('z_welding.procedure.qualification', string='Verfahrensprüfung', tracking=True)
    z_welding_work_sample_id = fields.Many2one('z_welding.work.sample', string='Arbeitsprobe', tracking=True)
    z_smallest_pipe_diameter = fields.Float(string='kleinster Rohrdurchmesser (mm)', tracking=True)
    z_sheet_thickness_from = fields.Float(string='Blechstärke von (mm)', tracking=True)
    z_sheet_thickness_to = fields.Float(string='Blechstärke bis (mm)', tracking=True)


class WeldingFeasibilityProcedureParameter(models.Model):
    _name = 'z_welding.feasibility.procedure_parameter'
    _description = 'Machbarkeitsprüfung Verfahrensparameter'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    z_feasibility_id = fields.Many2one('z_welding.feasibility', string='Machbarkeitsprüfung', required=True, ondelete='cascade')
    z_template_id = fields.Many2one('z_welding.feasibility.procedure_parameter.template', string='Vorlage', tracking=True)
    z_base_material_id = fields.Many2one('x_ipk_material', string='Grundwerkstoff', tracking=True)
    z_welding_procedure_id = fields.Many2one('z_welding.procedure', string='Schweissverfahren', tracking=True)
    z_group_ids = fields.Many2many('z_welding.feasibility.group', relation='z_procedure_parameter_group_rel', string='Gruppe', tracking=True)
    z_welding_joint_type_ids = fields.Many2many('z_welding.joint.type', relation='z_procedure_parameter_joint_type_rel', string='Nahtart', tracking=True)
    z_welding_filler_material_ids = fields.Many2many('z_welding.material.filler', relation='z_procedure_parameter_filler_rel', string='Schweisszusatz', tracking=True)
    z_welding_filler_material_purchase_ids = fields.Many2many('z_welding.material.filler.purchase', relation='z_procedure_parameter_filler_purchase_rel', string='Schweisszusatz Einkauf', tracking=True)
    z_welding_certificate_template_ids = fields.Many2many('z_welding.certificate.template', relation='z_procedure_parameter_cert_template_rel', string='Schweisserprüfung (SP)', tracking=True)
    z_welding_procedure_qualification_id = fields.Many2one('z_welding.procedure.qualification', string='Verfahrensprüfung', tracking=True)
    z_welding_work_sample_id = fields.Many2one('z_welding.work.sample', string='Arbeitsprobe', tracking=True)
    z_smallest_pipe_diameter = fields.Float(string='kleinster Rohrdurchmesser (mm)', tracking=True)
    z_sheet_thickness_from = fields.Float(string='Blechstärke von (mm)', tracking=True)
    z_sheet_thickness_to = fields.Float(string='Blechstärke bis (mm)', tracking=True)

    @api.onchange('z_template_id')
    def _onchange_template_id(self):
        """Load values from template when template is selected"""
        if self.z_template_id:
            template = self.z_template_id
            self.z_base_material_id = template.z_base_material_id
            self.z_welding_procedure_id = template.z_welding_procedure_id
            self.z_group_ids = template.z_group_ids
            self.z_welding_joint_type_ids = template.z_welding_joint_type_ids
            self.z_welding_filler_material_ids = template.z_welding_filler_material_ids
            self.z_welding_filler_material_purchase_ids = template.z_welding_filler_material_purchase_ids
            self.z_welding_certificate_template_ids = template.z_welding_certificate_template_ids
            self.z_welding_procedure_qualification_id = template.z_welding_procedure_qualification_id
            self.z_welding_work_sample_id = template.z_welding_work_sample_id
            self.z_smallest_pipe_diameter = template.z_smallest_pipe_diameter
            self.z_sheet_thickness_from = template.z_sheet_thickness_from
            self.z_sheet_thickness_to = template.z_sheet_thickness_to


class WeldingFeasibilityTemplate(models.Model):
    _name = 'z_welding.feasibility.template'
    _description = 'Prüfverfahren Vorlagen'

    name = fields.Char(string='Name', required=True)
    z_percentage = fields.Float(string='Anteil')
    z_source = fields.Selection([('internal', 'Intern'), ('external', 'Extern')], string='Durchführung')
    z_partner_id = fields.Many2one('res.partner', string='Verantwortlich')
    z_welding_feasibility_id = fields.Many2one('z_welding.feasibility', string='Machbarkeitsprüfung')


class WeldingFeasibilityTesting(models.Model):
    _name = 'z_welding.feasibility.testing'
    _description = 'Prüfverfahren'

    name = fields.Char(string='Name', required=True)
    z_percentage = fields.Float(string='Anteil')
    z_source = fields.Selection([('internal', 'Intern'), ('external', 'Extern')], string='Durchführung')
    z_partner_id = fields.Many2one('res.partner', string='Verantwortlich')
    z_feasibility_id = fields.Many2one('z_welding.feasibility', string='Machbarkeitsprüfung')
    z_welding_feasibility_template_id = fields.Many2one('z_welding.feasibility.template', string='Vorlage')

    @api.onchange('z_welding_feasibility_template_id')
    def _onchange_template_id(self):
        """Copy values from template when template is selected"""
        if self.z_welding_feasibility_template_id:
            template = self.z_welding_feasibility_template_id
            self.name = template.name
            self.z_percentage = template.z_percentage
            self.z_source = template.z_source
            self.z_partner_id = template.z_partner_id
    


class WeldingFeasibilityGroup(models.Model):
    _name = 'z_welding.feasibility.group'
    _description = 'Gruppe Überprüfung (Schweissen)'

    name = fields.Char(string='Name', required=True)
    z_description = fields.Text(string='Beschreibung')
