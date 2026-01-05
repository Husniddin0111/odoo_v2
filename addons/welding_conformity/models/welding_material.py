# -*- coding: utf-8 -*-

from odoo import models, fields, api


class WeldingMaterialFiller(models.Model):
    _name = 'z_welding.material.filler'
    _description = 'Zusatzwerkstoff (Schweissen)'

    name = fields.Char(string='Name', required=True)
    z_abbreviation = fields.Char(string='Abkürzung')
    z_description = fields.Text(string='Beschreibung')
    z_welding_material_filler_purchase_ids = fields.One2many('z_welding.material.filler.purchase', 'z_welding_material_filler_id', string='Zusatzwerkstoff Einkauf')
    display_name = fields.Char(string='Anzeigename', compute='_compute_display_name', store=True)

    @api.depends('z_abbreviation', 'name')
    def _compute_display_name(self):
        for record in self:
            if record.z_abbreviation and record.name:
                record.display_name = f"{record.z_abbreviation} - {record.name}"
            else:
                record.display_name = record.name or record.z_abbreviation or ''


class WeldingMaterialFillerPurchase(models.Model):
    _name = 'z_welding.material.filler.purchase'
    _description = 'Zusatzwerkstoff Einkauf (Schweissen)'

    name = fields.Char(string='Markenname', required=True)
    z_partner_id = fields.Many2one('res.partner', string='Lieferant')
    z_welding_material_filler_id = fields.Many2one('z_welding.material.filler', string='Zusatzwerkstoff')


class WeldingMaterialFillerDetail(models.Model):
    _name = 'z_welding.material.filler.detail'
    _description = 'Zusatzwerkstoff Detail'

    name = fields.Char(string='Name', required=True)
    z_abbreviation = fields.Char(string='Abkürzung')
    display_name = fields.Char(string='Anzeigename', compute='_compute_display_name', store=True)

    @api.depends('z_abbreviation', 'name')
    def _compute_display_name(self):
        for record in self:
            if record.z_abbreviation and record.name:
                record.display_name = f"{record.z_abbreviation} - {record.name}"
            else:
                record.display_name = record.name or record.z_abbreviation or ''


class WeldingGas(models.Model):
    _name = 'z_welding.gas'
    _description = 'Gas'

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


class WeldingElectrode(models.Model):
    _name = 'z_welding.electrode'
    _description = 'Elektrode (Schweissen)'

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


class WeldingMaterialFillerDryingRequirements(models.Model):
    _name = 'z_welding.material.filler.drying_requirements'
    _description = 'Trocknung Schweisszusatz'

    name = fields.Char(string='Name', required=True)
    z_temperature = fields.Float(string='Temperatur (°C)')
    z_duration_hours = fields.Float(string='Dauer (h)')
    z_description = fields.Text(string='Beschreibung')
    z_active = fields.Boolean(string='Aktiv', default=True)
