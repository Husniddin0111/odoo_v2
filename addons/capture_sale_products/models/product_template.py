from odoo import models, fields, api

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    z_welding_feasibility_status = fields.Selection(
        selection=[
            ('unknown', 'Unknown'),
            ('feasible', 'Feasible'),
            ('not_feasible', 'Not feasible'),
        ],
        string='Welding feasibility',
        default='unknown',
    )

    def _normalize_welding_status(self, vals):
        # Ensure z_welding_feasibility_status is either a valid key or False.
        field_name = 'z_welding_feasibility_status'
        field = self._fields.get(field_name)
        if not field:
            return

        # selection = [(key, label), ...]
        selection = field.selection or []
        if callable(selection):
            selection = selection(self.env)

        valid_keys = {key for key, _label in selection}

        value = vals.get(field_name)
        if value is None:
            default_value = getattr(field, 'default', None)
            if default_value and default_value in valid_keys:
                vals[field_name] = default_value
            else:
                vals[field_name] = next(iter(valid_keys), False) if valid_keys else False
        else:
            if value not in valid_keys:
                vals[field_name] = next(iter(valid_keys), False) if valid_keys else False

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._normalize_welding_status(vals)
        return super(ProductTemplate, self).create(vals_list)
