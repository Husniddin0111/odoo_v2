# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import UserError


class WeldingProcedureSpecification(models.Model):
    _name = 'z_welding.procedure.specification'
    _description = 'Schweissanweisung (WPS)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'z_date desc, id desc'

    name = fields.Char(string='Name', required=True, tracking=True)
    z_base_material_id = fields.Many2one('x_ipk_material', string='Grundwerkstoff', tracking=True)
    z_welding_procedure_id = fields.Many2one('z_welding.procedure', string='Schweissverfahren', tracking=True)
    z_partner_id = fields.Many2one('res.partner', string='Kunde', tracking=True)
    z_product_id = fields.Many2one('product.product', string='Produkt', tracking=True)
    z_welding_procedure_qualification_id = fields.Many2one('z_welding.procedure.qualification', string='Verfahrensprüfung (WPAR-Nr.)', tracking=True)
    z_welding_joint_type_ids = fields.Many2many('z_welding.joint.type', relation='z_wps_joint_type_rel', string='Nahtart', tracking=True)
    z_fugal_form_id = fields.Many2one('z_welding.fugal.form', string='Fugenform', tracking=True)
    z_fugal_form_levels = fields.Selection([('single', 'einlagig'), ('multi', 'mehrlagig')], string='Fugenform Lagen', tracking=True)
    z_joint_preparation_ids = fields.Many2many('z_welding.joint.preparation', relation='z_wps_joint_preparation_rel', string='Nahtvorbereitung', tracking=True)
    z_welding_arc_type_id = fields.Many2one('z_welding.arc.type', string='Lichtbogenarten (Tropfenübergang)', tracking=True)
    z_drawing_number = fields.Char(string='Zeichnungsnummer', compute='_compute_product_fields', store=True, tracking=True)
    z_index = fields.Char(string='Index', compute='_compute_product_fields', store=True, tracking=True)
    z_group_ids = fields.Many2many('z_welding.feasibility.group', relation='z_wps_group_rel', string='Gruppe', tracking=True)
    z_workpiece_thickness_min = fields.Float(string='Werkstückdicke min. (mm)', tracking=True)
    z_workpiece_thickness_max = fields.Float(string='Werkstückdicke max. (mm)', tracking=True)
    z_outer_diameter = fields.Char(string='Aussendurchmesser (mm)', tracking=True)
    z_welding_position_ids = fields.Many2many('z_welding.position.iso6947', relation='z_wps_position_rel', string='Schweissposition (ISO 6947)', tracking=True)
    z_weld_execution_type_ids = fields.Many2many('z_weld.execution.type', relation='z_wps_execution_type_rel', string='Nahtausführung', tracking=True)
    z_image_connection_creation_id = fields.Many2one('z_welding.procedure.specification.images', string='Bild Verbindung', tracking=True)
    z_image_welding_sequence_id = fields.Many2one('z_welding.procedure.specification.images', string='Bild Schweissfolge', tracking=True)
    # Related preview images for form display
    z_image_connection_creation_preview = fields.Binary(
        string='Bild Verbindung Vorschau',
        related='z_image_connection_creation_id.z_image',
        readonly=True,
    )
    z_image_welding_sequence_preview = fields.Binary(
        string='Bild Schweissfolge Vorschau',
        related='z_image_welding_sequence_id.z_image',
        readonly=True,
    )
    # HTML text fields for image descriptions
    z_image_connection_description = fields.Html(string='Beschreibung Verbindung')
    z_image_welding_sequence_description = fields.Html(string='Beschreibung Schweissfolge')
    z_welding_joint_specification_ids = fields.Many2many('z_welding.joint.specification', relation='z_wps_joint_spec_rel', string='Schweissnaht Spezifikationen', tracking=True)
    z_welding_material_filler_id = fields.Many2one('z_welding.material.filler', string='Zusatzwerkstoff', tracking=True)
    z_welding_material_filler_detail_ids = fields.Many2many('z_welding.material.filler.detail', relation='z_wps_filler_detail_rel', string='Zusatzwerkstoff Detail', tracking=True)
    z_welding_material_filler_purchase_id = fields.Many2one('z_welding.material.filler.purchase', string='Zusatzwerkstoff Einkauf', tracking=True)
    z_protective_gas_id = fields.Many2one('z_welding.gas', string='Schutzgas', tracking=True)
    z_protective_gas_flow_rate_min = fields.Float(string='Gasdurchfluss Schutzgas min. (l/min)', tracking=True)
    z_protective_gas_flow_rate_max = fields.Float(string='Gasdurchfluss Schutzgas max. (l/min)', tracking=True)
    z_preheat_temperature = fields.Char(string='Vorwärmetemperatur (°C)', tracking=True)
    z_forming_gas_id = fields.Many2one('z_welding.gas', string='Formiergas', tracking=True)
    z_forming_gas_flow_rate_min = fields.Float(string='Gasdurchfluss Formiergas min. (l/min)', tracking=True)
    z_forming_gas_flow_rate_max = fields.Float(string='Gasdurchfluss Formiergas max. (l/min)', tracking=True)
    z_welding_electrode_id = fields.Many2one('z_welding.electrode', string='Elektrode', tracking=True)
    z_intermediate_temperature_min = fields.Float(string='Zwischenlagentemperatur min. (°C)', tracking=True)
    z_intermediate_temperature_max = fields.Float(string='Zwischenlagentemperatur max. (°C)', tracking=True)
    
    # New fields as requested
    z_material_filler_drying_id = fields.Many2one('z_welding.material.filler.drying_requirements', string='Trocknung Schweisszusatz', tracking=True)
    z_surface_preparation_ids = fields.Many2many('z_welding.joint.conditioning', relation='z_wps_surface_preparation_rel', string='Vorbereitung Oberfläche', tracking=True)
    z_seam_cleaning_ids = fields.Many2many('z_welding.joint.conditioning', relation='z_wps_seam_cleaning_rel', string='Nahtreinigung', tracking=True)
    z_welding_bead_ids = fields.Many2many('z_welding.joint.bead', relation='z_wps_welding_bead_rel', string='Schweissraupe', tracking=True)
    z_comment = fields.Html(string='Weitere Informationen')
    z_date = fields.Date(string='Datum', default=fields.Date.context_today, tracking=True)
    z_welding_supervisor_id = fields.Many2one('res.partner', string='Schweissaufsicht', tracking=True)
    
    # Signature Fields
    z_signature = fields.Binary(string='Signatur', copy=False)
    z_signature_date = fields.Datetime(string='Signatur Datum', readonly=True)
    z_signature_user_id = fields.Many2one('res.users', string='Signiert von', readonly=True)
    z_is_signed = fields.Boolean(string='Signiert', compute='_compute_is_signed', store=True)

    @api.depends('z_signature')
    def _compute_is_signed(self):
        for record in self:
            record.z_is_signed = bool(record.z_signature)
            
    def action_set_signature(self):
        """Set stored user signature with authorization check"""
        log_value = None
        user = self.env.user
        type_context = self.env.context.get('type', False)
        
        # Check authorization - only Schweissaufsicht can sign
        if self.z_welding_supervisor_id and self.z_welding_supervisor_id.user_ids:
            authorized_user = self.z_welding_supervisor_id.user_ids[0]
            if user.id != authorized_user.id:
                raise UserError(f"Nur die Schweissaufsicht ({authorized_user.name}) ist berechtigt, diese WPS zu unterschreiben.")
        elif not self.z_welding_supervisor_id:
            raise UserError("Es muss eine Schweissaufsicht festgelegt werden, bevor die WPS unterschrieben werden kann.")
        
        # Find user's stored signature
        found_sigs = self.env["x_user.signature"].search([
            "&", ("x_user", "!=", False), ("x_user.id", "=", user.id)
        ])
        
        if len(found_sigs) == 0:
            raise UserError(f"Keine Unterschrift für {user.name} gespeichert.")
        
        if not found_sigs[0].x_signature:
            raise UserError(f"Keine Unterschrift für {user.name} gespeichert.")
        
        # Set the signature
        if type_context == "unterschrift_schweissaufsicht":
            self.write({
                "z_signature": found_sigs[0].x_signature,
                "z_signature_date": fields.Datetime.now(),
                "z_signature_user_id": user.id,
                "z_date": fields.Date.today() if not self.z_date else self.z_date,
            })
            log_value = "WPS_SIGNED"
            
        # Add log note in German
        if log_value:
            self.message_post(
                body=f"WPS wurde von {user.name} (Schweissaufsicht) am {fields.Datetime.now().strftime('%d.%m.%Y %H:%M')} unterschrieben.",
                message_type='comment'
            )
            
        # Return reload action to refresh the form
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }

    def action_change_signature(self):
        """Open signature change dialog"""
        user = self.env.user
        
        # Find existing signature
        found_sigs = self.env["x_user.signature"].search([
            "&", ("x_user", "!=", False), ("x_user.id", "=", user.id)
        ])
        
        res_id = None
        if len(found_sigs) > 0:
            res_id = found_sigs[0].id
            
        return {
            'view_mode': 'form',
            'res_model': 'x_user.signature',
            'type': 'ir.actions.act_window',
            'res_id': res_id,
            'target': "new",
            'context': {
                'default_x_user': user.id,
            }
        }

    @api.depends('z_product_id.product_tmpl_id.x_studio_zeichnungsnummer', 'z_product_id.product_tmpl_id.x_studio_indexnummer')
    def _compute_product_fields(self):
        for record in self:
            if record.z_product_id and record.z_product_id.product_tmpl_id:
                record.z_drawing_number = record.z_product_id.product_tmpl_id.x_studio_zeichnungsnummer or ''
                record.z_index = record.z_product_id.product_tmpl_id.x_studio_indexnummer or ''
            else:
                record.z_drawing_number = ''
                record.z_index = ''


            
    def _clear_signature(self):
        """Clear signature when document is modified"""
        for record in self:
            if record.z_signature:
                record.z_signature = False
                record.z_signature_date = False
                record.z_signature_user_id = False
    
    def write(self, vals):
        """Override write to clear signature when fields are updated"""
        # List of fields that should clear the signature when modified
        signature_clearing_fields = [
            'z_welding_procedure_id', 'z_partner_id', 'z_product_id', 'z_base_material_id',
            'z_welding_procedure_qualification_id', 'z_welding_joint_type_ids', 'z_fugal_form_id',
            'z_fugal_form_levels', 'z_joint_preparation_ids', 'z_welding_arc_type_id',
            'z_group_ids', 'z_workpiece_thickness_min', 'z_workpiece_thickness_max',
            'z_outer_diameter', 'z_welding_position_ids', 'z_weld_execution_type_ids',
            'z_image_connection_creation_id', 'z_image_welding_sequence_id',
            'z_image_connection_description', 'z_image_welding_sequence_description',
            'z_welding_joint_specification_ids', 'z_welding_material_filler_id',
            'z_welding_material_filler_detail_ids', 'z_welding_material_filler_purchase_id',
            'z_protective_gas_id', 'z_protective_gas_flow_rate_min', 'z_protective_gas_flow_rate_max',
            'z_preheat_temperature', 'z_forming_gas_id', 'z_forming_gas_flow_rate_min',
            'z_forming_gas_flow_rate_max', 'z_welding_electrode_id', 'z_intermediate_temperature_min',
            'z_intermediate_temperature_max', 'z_comment'
        ]
        
        # Only clear signature if it's not a signature-related update
        signature_fields = ['z_signature', 'z_signature_date', 'z_signature_user_id']
        is_signature_update = any(field in vals for field in signature_fields)
        
        # Check if any of the signature-clearing fields are being updated
        if not is_signature_update and any(field in vals for field in signature_clearing_fields):
            # Log signature clearing for records that had signatures
            for record in self:
                if record.z_signature:
                    record.message_post(
                        body=f"Unterschrift wurde durch Änderung technischer Daten automatisch entfernt am {fields.Datetime.now().strftime('%d.%m.%Y %H:%M')}. Eine erneute Unterschrift ist erforderlich.",
                        message_type='comment'
                    )
            
            vals.update({
                'z_signature': False,
                'z_signature_date': False,
                'z_signature_user_id': False,
            })
        
        return super().write(vals)

    @api.model
    def create(self, vals):
        if 'name' not in vals or not vals['name']:
            vals['name'] = self.env['ir.sequence'].next_by_code('z_welding.procedure.specification') or 'New'
        return super().create(vals)


class WeldingProcedureSpecificationImages(models.Model):
    _name = 'z_welding.procedure.specification.images'
    _description = 'Schweissanweisung (WPS) Bilder'

    name = fields.Char(string='Name', required=True)
    z_image = fields.Binary(string='Bild')
    z_type = fields.Selection([('connection', 'Gestaltung der Verbindung'), ('sequence', 'Schweissfolge')], string='Art')


class WeldingJointPreparation(models.Model):
    _name = 'z_welding.joint.preparation'
    _description = 'Nahtvorbereitung'
    _order = 'z_name'
    _rec_name = 'z_name'

    z_name = fields.Char(string='Name', required=True)

    @api.model
    def name_create(self, name):
        """Create a new record from name (used by many2many_tags widget)"""
        if name:
            record = self.create({'z_name': name})
            return record.name_get()[0]
        return False


class WeldingProcedureQualification(models.Model):
    _name = 'z_welding.procedure.qualification'
    _description = 'Verfahrensprüfung (VP)'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True, tracking=True)
    z_attachment = fields.Binary(string='Anhang')
