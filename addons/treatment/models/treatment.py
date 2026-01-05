from odoo import models, fields, api, _


class Treatment(models.Model):
    _name = 'x_treatment'
    _description = 'Bearbeitungsschritte'
    _order = 'id'

    # Custom fields - exactly as defined in Studio
    x_name = fields.Char(
        string='Name',
        tracking=False,  # "Enable Ordered Tracking: 0" in Studio
        copy=False,  # "Copied?" unchecked in Studio
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )
    
    x_studio_dauer = fields.Float(
        string='Dauer',
        tracking=False,  # "Enable Ordered Tracking: 0" in Studio
        copy=False,  # "Copied?" unchecked in Studio
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )
    
    x_studio_treatment_short = fields.Char(
        string='Treatment Abbreviation',  # Correct label from Studio
        tracking=False,  # "Enable Ordered Tracking: 0" in Studio
        copy=False,  # "Copied?" unchecked in Studio
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )
    
    x_studio_field_NekvY = fields.Many2many(
        'x_treat_purtext',  # Related model from Studio
        'x_x_treat_purtext_x_treatment_rel',  # Relation table name
        'x_treatment_id',  # Column 1
        'x_treat_purtext_id',  # Column 2
        string='Einkaufstexte Bearbeitungsschritte',
        tracking=False,  # "Enable Ordered Tracking: 0" in Studio
        copy=False,  # "Copied?" unchecked in Studio
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )
    
    x_studio_treatment_suppliers = fields.Many2many(
        'res.partner',
        'x_res_partner_x_treatment_rel',  # Relation table from Studio
        'x_treatment_id',  # Column 1 from Studio
        'res_partner_id',  # Column 2 from Studio
        string='Treatment Suppliers',
        tracking=False,  # "Enable Ordered Tracking: 0" in Studio
        copy=False,  # "Copied?" unchecked in Studio
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )

    def name_get(self):
        """Custom display name"""
        result = []
        for record in self:
            name = record.x_name or f'Treatment {record.id}'
            result.append((record.id, name))
        return result
