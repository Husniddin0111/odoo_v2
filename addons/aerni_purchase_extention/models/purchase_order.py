from odoo import api, models
from odoo.tools.misc import formatLang


class PurchaseOrder(models.Model):
    """
    Extended Purchase Order model that handles additional cost calculations and tax adjustments.
    
    This model extends the standard Odoo purchase order to include:
    - Custom tax total calculations that incorporate extra line costs
    - Proper handling of untaxed amounts including additional costs
    - Consistent total amount calculations across the purchase order
    
    The extension ensures that extra costs on purchase order lines are properly
    included in calculations while maintaining tax compliance.
    """
    _inherit = 'purchase.order'

    @api.depends_context('lang')
    @api.depends('order_line.taxes_id', 'order_line.price_subtotal', 'order_line.x_extra_cost_calc', 'amount_total',
                 'amount_untaxed')
    def _compute_tax_totals(self):
        """
        Compute tax totals for purchase orders with extra cost handling.
        
        This method extends the standard tax calculation to properly handle extra costs
        that may be added to purchase order lines. It ensures that:
        
        1. Standard tax calculations are performed first using the parent implementation
        2. Extra costs are included in the untaxed amount calculations
        3. Total amounts remain consistent with the updated untaxed amounts
        4. All amounts are properly formatted according to the current language
        
        The method recalculates:
        - Untaxed amounts including extra line costs
        - Total amounts to maintain consistency
        - Formatted versions of all amounts for display purposes
        
        Returns:
            None: Updates the tax_totals dictionary on each purchase order record
        """
        super(PurchaseOrder, self)._compute_tax_totals()

        for order in self:
            if not order.tax_totals:
                order.tax_totals = {}

            currency = order.currency_id or order.company_id.currency_id

            new_amount_untaxed = sum(
                line.price_subtotal for line in order.order_line.filtered(lambda l: not l.display_type)
            )

            previous_amount_untaxed = order.tax_totals.get('amount_untaxed', 0.0)
            delta_untaxed = new_amount_untaxed - previous_amount_untaxed

            order.tax_totals['amount_untaxed'] = new_amount_untaxed
            order.tax_totals['formatted_amount_untaxed'] = formatLang(self.env, new_amount_untaxed, currency_obj=currency)

            current_amount_total = order.tax_totals.get('amount_total', previous_amount_untaxed)
            new_amount_total = current_amount_total + delta_untaxed
            order.tax_totals['amount_total'] = new_amount_total
            order.tax_totals['formatted_amount_total'] = formatLang(self.env, new_amount_total, currency_obj=currency)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('partner_id'):
                partner = self.env['res.partner'].browse(vals['partner_id'])
                if partner and partner.x_studio_field_uOIXH:
                    vals['incoterm_id'] = partner.x_studio_field_uOIXH.id

        return super().create(vals_list)

    def write(self, vals):
        # If partner_id is changed in this write
        if 'partner_id' in vals:
            partner = self.env['res.partner'].browse(vals['partner_id'])
            if partner and partner.x_studio_field_uOIXH:
                vals['incoterm_id'] = partner.x_studio_field_uOIXH.id
            else:
                vals['incoterm_id'] = False

        return super().write(vals)

