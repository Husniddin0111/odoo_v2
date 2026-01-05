# -*- coding: utf-8 -*-

from odoo import models, fields, api


class UserSignature(models.Model):
    _name = 'x_user.signature'
    _description = 'User Signature'
    _rec_name = 'x_user'
    _order = 'x_user'

    x_user = fields.Many2one('res.users', string='User', required=True)
    x_signature = fields.Binary(string='Signature', required=True)
    
    @api.model
    def create(self, vals):
        # Ensure only one signature per user
        existing = self.search([('x_user', '=', vals.get('x_user'))])
        if existing:
            existing.x_signature = vals.get('x_signature')
            return existing
        return super().create(vals)