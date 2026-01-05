from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ResPartnerBank(models.Model):
    _inherit = 'res.partner.bank'

    company_id = fields.Many2one('res.company', 'Company',related=False, readonly=False)

    @api.model
    def default_get(self, fields):
        res = super(ResPartnerBank, self).default_get(fields)

        # ✅ Set company_id from the partner if available in context
        partner_id = self._context.get('default_partner_id')
        if partner_id:
            partner = self.env['res.partner'].browse(partner_id)
            if partner.company_id:
                res['company_id'] = partner.company_id.id

        return res

