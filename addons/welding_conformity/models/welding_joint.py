# -*- coding: utf-8 -*-

from odoo import models, fields, api


class WeldingJointType(models.Model):
    _name = 'z_welding.joint.type'
    _description = 'Schweissnahtarten'

    name = fields.Char(string='Name', required=True)
    z_abbreviation = fields.Char(string='Abkürzung')
    z_description = fields.Text(string='Beschreibung')
    z_mit_hv = fields.Boolean(string='mit HV', default=False)
    display_name = fields.Char(string='Anzeigename', compute='_compute_display_name', store=True)

    @api.depends('z_abbreviation', 'name', 'z_mit_hv')
    def _compute_display_name(self):
        for record in self:
            if record.z_abbreviation and record.name:
                base_display = f"{record.z_abbreviation} - {record.name}"
            else:
                base_display = record.name or record.z_abbreviation or ''
            
            if record.z_mit_hv:
                record.display_name = f"{base_display} (HV)"
            else:
                record.display_name = base_display


class WeldingJointSpecification(models.Model):
    _name = 'z_welding.joint.specification'
    _description = 'Schweissnaht Spezifikation'

    name = fields.Char(string='Name', required=True)
    z_welding_bead_ids = fields.Many2many('z_welding.joint.bead', relation='z_joint_spec_bead_rel', string='Schweiss-Raupe')
    z_welding_filler_diameter = fields.Float(string='Durchmesser des Zusatzwerkstoffes (mm)')
    z_amperage_min = fields.Float(string='Stromstärke min (A)')
    z_amperage_max = fields.Float(string='Stromstärke max (A)')
    z_tension_min = fields.Float(string='Spannung min (V)')
    z_tension_max = fields.Float(string='Spannung max (V)')
    z_current_type_id = fields.Many2one('z_welding.joint.specification.current_type', string='Polung')
    z_wire_feed_min = fields.Float(string='Draht-Vorschub min (m/min)')
    z_wire_feed_max = fields.Float(string='Draht-Vorschub max (m/min)')
    z_feed_rate_min = fields.Float(string='Vorschubgeschwindigkeit min (cm/min)')
    z_feed_rate_max = fields.Float(string='Vorschubgeschwindigkeit max (cm/min)')
    z_heat_input_min = fields.Float(string='Streckenenergie min (KJ/cm)')
    z_heat_input_max = fields.Float(string='Streckenenergie max (KJ/cm)')


class WeldingJointSpecificationCurrentType(models.Model):
    _name = 'z_welding.joint.specification.current_type'
    _description = 'Schweissnaht Polung'

    name = fields.Char(string='Name', required=True)
    z_abbreviation = fields.Char(string='Abkürzung')
    z_description = fields.Text(string='Beschreibung')
    display_name = fields.Char(string='Anzeigename', compute='_compute_display_name', store=True)

    @api.depends('z_abbreviation', 'name')
    def _compute_display_name(self):
        for record in self:
            if record.z_abbreviation and record.name:
                record.display_name = f"{record.z_abbreviation} - {record.name}"
            else:
                record.display_name = record.name or record.z_abbreviation or ''


class WeldingJointPreparation(models.Model):
    _name = 'z_welding.joint.preparation'
    _description = 'Schweissnahtvorbereitung'

    z_name = fields.Char(string='Name', required=True)
    z_description = fields.Text(string='Beschreibung')


class WeldingJointQuality(models.Model):
    _name = 'z_welding.joint.quality'
    _description = 'Schweissnahtgüteklasse'

    name = fields.Char(string='Name', required=True)
    z_description = fields.Text(string='Beschreibung')


class WeldingJointConditioning(models.Model):
    _name = 'z_welding.joint.conditioning'
    _description = 'Schweissnaht Konditionierung'

    name = fields.Char(string='Name', required=True)
    z_abbreviation = fields.Char(string='Abkürzung')
    z_description = fields.Text(string='Beschreibung')
    z_type = fields.Selection([
        ('surface_preparation', 'Oberflächenvorbereitung'),
        ('seam_cleaning', 'Nahtreinigung'),
        ('both', 'Beides')
    ], string='Typ', default='both')
    z_active = fields.Boolean(string='Aktiv', default=True)
    display_name = fields.Char(string='Anzeigename', compute='_compute_display_name', store=True)

    @api.depends('z_abbreviation', 'name')
    def _compute_display_name(self):
        for record in self:
            if record.z_abbreviation and record.name:
                record.display_name = f"{record.z_abbreviation} - {record.name}"
            else:
                record.display_name = record.name or record.z_abbreviation or ''


class WeldingJointBead(models.Model):
    _name = 'z_welding.joint.bead'
    _description = 'Schweissraupe'

    name = fields.Char(string='Name', required=True)
    z_sequence = fields.Integer(string='Reihenfolge', default=10)
    z_description = fields.Text(string='Beschreibung')
    z_layer_type = fields.Selection([
        ('root', 'Wurzellage'),
        ('fill', 'Fülllage'),
        ('cap', 'Decklage')
    ], string='Lagentyp')
    z_welding_current_min = fields.Float(string='Schweissstrom min (A)')
    z_welding_current_max = fields.Float(string='Schweissstrom max (A)')
    z_voltage_min = fields.Float(string='Spannung min (V)')
    z_voltage_max = fields.Float(string='Spannung max (V)')
    z_travel_speed_min = fields.Float(string='Vorschubgeschwindigkeit min (cm/min)')
    z_travel_speed_max = fields.Float(string='Vorschubgeschwindigkeit max (cm/min)')
    z_active = fields.Boolean(string='Aktiv', default=True)
