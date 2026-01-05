from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class SupplierContract(models.Model):
    _name = 'x_supplier_contracts'
    _description = 'Lieferantenverträge'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'id'

    # Custom fields - exactly as defined in Studio
    x_name = fields.Char(
        string='Name',
        tracking=True,
        copy=True,
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )
    
    x_company_id = fields.Many2one(
        'res.company',
        string='Unternehmen',
        tracking=True,
        copy=True,
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
        ondelete='set null',
    )
    
    x_owner = fields.Many2one(
        'res.users',
        string='Verantwortlich',
        tracking=True,
        copy=True,
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
        ondelete='set null',
    )
    
    x_supplier = fields.Many2one(
        'res.partner',
        string='Lieferant',
        tracking=True,
        copy=True,
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
        ondelete='set null',
    )
    
    x_is_active = fields.Boolean(
        string='Aktiv',
        tracking=True,
        copy=True,
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )
    
    x_is_sensitive_data = fields.Boolean(
        string='Sensible Daten',
        tracking=True,
        copy=True,
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )
    
    x_no_deadline = fields.Boolean(
        string='Ohne Ablaufdatum',
        tracking=True,
        copy=True,
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )
    
    x_next_termination_date_deadline = fields.Date(
        string='Ablauf- oder Kündigungsfrist',
        tracking=True,
        copy=True,
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )
    
    x_reminder_weeks = fields.Integer(
        string='Erinnerung X Wochen vorher',
        tracking=True,
        copy=True,
        index=False,
        required=False,
        readonly=False,
        help='',
        blacklist_in_web_form=True,
    )
    
    x_type = fields.Selection([
        ('supplier_contract', 'Lieferantenverträge'),
        ('authorisations', 'Bewilligungen'),
        ('admission', 'Zulassung'),
        ('certificate', 'Zertifikat'),
        ('customer_contract', 'Kundenvertrag'),
        ('insurance', 'Versicherung'),
        ('subscription', 'Abonnement'),
    ], string='Typ', tracking=True, copy=True, index=False, required=False, readonly=False, 
       help='', blacklist_in_web_form=True)

    @api.onchange('x_type')
    def _onchange_x_type(self):
        """Handle field visibility based on type"""
        if self.x_type == 'supplier_contract':
            self.x_next_termination_date_deadline = False
        else:
            self.x_next_termination_date_deadline = False

    def name_get(self):
        """Custom display name"""
        result = []
        for record in self:
            name = record.x_name or f'Contract {record.id}'
            result.append((record.id, name))
        return result
