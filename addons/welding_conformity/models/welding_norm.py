# -*- coding: utf-8 -*-

from odoo import models, fields, api


class WeldingNorm(models.Model):
    _name = 'z_welding.norm'
    _description = 'Normen (Schweissen)'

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


class WeldingNormClassification(models.Model):
    _name = 'z_welding.norm.classification'
    _description = 'Normen und Klassifikationen'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    z_welding_norm_id = fields.Many2one('z_welding.norm', string='Normenbezug', required=True, tracking=True)
    z_welding_inspection_classification_id = fields.Many2one('z_welding.inspection.classification', string='Klassifikationsstufe', tracking=True)
    z_welding_construction_type_id = fields.Many2one('z_welding.construction.type', string='Prüfklasse', tracking=True)
    z_welding_joint_quality_id = fields.Many2one('z_welding.joint.quality', string='Schweissnahtgüteklasse', tracking=True)
    z_welding_quality_level_iso5817_id = fields.Many2one('z_welding.quality.level.iso5817', string='Bewertungsgruppe EN ISO 5817', tracking=True)
    z_welding_ped_category_id = fields.Many2one('z_welding.ped.category', string='DGRL Kategorie', tracking=True)

    _sql_constraints = [
        ('unique_norm_classification', 'UNIQUE(z_welding_norm_id)', 'Es kann nur eine Klassifikation pro Normenbezug geben!')
    ]

    @api.model
    def create(self, vals):
        # Ensure only one record per Normenbezug
        if 'z_welding_norm_id' in vals:
            existing = self.search([('z_welding_norm_id', '=', vals['z_welding_norm_id'])])
            if existing:
                raise ValueError(f"Eine Klassifikation für diesen Normenbezug existiert bereits!")
        return super().create(vals)

    def write(self, vals):
        # Ensure only one record per Normenbezug when updating
        if 'z_welding_norm_id' in vals:
            for record in self:
                existing = self.search([('z_welding_norm_id', '=', vals['z_welding_norm_id']), ('id', '!=', record.id)])
                if existing:
                    raise ValueError(f"Eine Klassifikation für diesen Normenbezug existiert bereits!")
        return super().write(vals)

    def name_get(self):
        result = []
        for record in self:
            name = record.z_welding_norm_id.name if record.z_welding_norm_id else 'Neue Klassifikation'
            result.append((record.id, name))
        return result


class WeldingQualityLevelIso5817(models.Model):
    _name = 'z_welding.quality.level.iso5817'
    _description = 'Bewertungsgruppe EN ISO 5817'

    name = fields.Char(string='Name', required=True)
    z_description = fields.Text(string='Beschreibung')


class WeldingPedCategory(models.Model):
    _name = 'z_welding.ped.category'
    _description = 'DGRL Kategorie'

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
