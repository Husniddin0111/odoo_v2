# -*- coding: utf-8 -*-

from odoo import models, fields, api


class WeldingProcedure(models.Model):
    _name = 'z_welding.procedure'
    _description = 'Schweissverfahren'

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


class WeldingProductForm(models.Model):
    _name = 'z_welding.product.form'
    _description = 'Erzeugnisform'

    name = fields.Char(string='Name', required=True)
    z_description = fields.Text(string='Beschreibung')


class WeldingFugalForm(models.Model):
    _name = 'z_welding.fugal.form'
    _description = 'Fugenform'

    name = fields.Char(string='Name', required=True)
    z_description = fields.Text(string='Beschreibung')


class WeldingArcType(models.Model):
    _name = 'z_welding.arc.type'
    _description = 'Lichtbogenart'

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


class WeldingPositionIso6947(models.Model):
    _name = 'z_welding.position.iso6947'
    _description = 'Schweissposition ISO 6947'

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


class WeldExecutionType(models.Model):
    _name = 'z_weld.execution.type'
    _description = 'Ausführungsart der Schweissung'

    name = fields.Char(string='Name', required=True)
    z_abbreviation = fields.Char(string='Abkürzung')
    z_description = fields.Text(string='Beschreibung')
    z_denotation_en = fields.Char(string='Englische Bezeichnung')
    display_name = fields.Char(string='Anzeigename', compute='_compute_display_name', store=True)

    @api.depends('z_abbreviation', 'name')
    def _compute_display_name(self):
        for record in self:
            if record.z_abbreviation and record.name:
                record.display_name = f"{record.z_abbreviation} - {record.name}"
            else:
                record.display_name = record.name or record.z_abbreviation or ''


class WeldingProcedureQualification(models.Model):
    _name = 'z_welding.procedure.qualification'
    _description = 'Verfahrensprüfung (VP)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name desc, id desc'

    name = fields.Char(string='Bezeichnung VP', help='Bezeichnung VP', required=True, tracking=True)
    z_welding_procedure_id = fields.Many2one('z_welding.procedure', string='Schweissverfahren', tracking=True)
    z_welding_product_form_id = fields.Many2one('z_welding.product.form', string='Produktform', tracking=True)
    z_gruppe_zusatzwerkstoff = fields.Char(string='Gruppe Zusatzwerkstoff', tracking=True)
    z_welding_material_filler_id = fields.Many2one('z_welding.material.filler', string='Zusatzwerkstoff', tracking=True)
    z_base_material_id = fields.Many2one('x_ipk_material', string='Grundwerkstoff', tracking=True)
    z_welding_joint_type_id = fields.Many2one('z_welding.joint.type', string='Nahtart', tracking=True)
    z_sheet_thickness_from = fields.Float(string='Blechstärke von (mm)', tracking=True)
    z_sheet_thickness_to = fields.Float(string='Blechstärke bis (mm)', tracking=True)
    z_pipe = fields.Selection([('yes', 'Ja'), ('no', 'Nein')], string='Rohr', tracking=True)
    z_pipe_diameter_from = fields.Float(string='Rohrdurchmesser von (mm)', tracking=True)
    z_pipe_diameter_to = fields.Float(string='Rohrdurchmesser bis (mm)', tracking=True)
    z_welding_position_iso6947_id = fields.Many2one('z_welding.position.iso6947', string='Schweissposition ISO 6947', tracking=True)


class WeldingWorkSample(models.Model):
    _name = 'z_welding.work.sample'
    _description = 'Arbeitsprobe'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Name', required=True, tracking=True)
    z_employee_id = fields.Many2one('hr.employee', string='Mitarbeiter', tracking=True)
    z_description = fields.Text(string='Beschreibung', tracking=True)
    z_date = fields.Date(string='Datum', default=fields.Date.context_today, tracking=True)
    z_status = fields.Selection([
        ('draft', 'Entwurf'),
        ('in_progress', 'In Bearbeitung'),
        ('completed', 'Abgeschlossen'),
        ('cancelled', 'Abgebrochen')
    ], string='Status', default='draft', tracking=True)
