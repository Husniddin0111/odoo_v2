# -*- coding: utf-8 -*-

from odoo import models, fields, api


class WeldingInspectionClassification(models.Model):
    _name = 'z_welding.inspection.classification'
    _description = 'Klassifikationsstufe (Schweissen)'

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


class WeldingConstructionType(models.Model):
    _name = 'z_welding.construction.type'
    _description = 'Prüfklasse (Schweissen)'

    name = fields.Char(string='Name', required=True)
    z_description = fields.Text(string='Beschreibung')
