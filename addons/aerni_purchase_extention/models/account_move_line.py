from odoo import api, models, fields


class AccountMoveLine(models.Model):
    """
    Extended Account Move Line model for handling additional costs.
    
    This model extends the standard Odoo account move line to include
    extra costs that can be added to product lines. These extra costs
    are added to the subtotal but remain untaxed.
    
    Fields:
        extra_cost: Additional cost amount to be added to the line total
    """
    _inherit = 'account.move.line'

    extra_cost = fields.Float(
        string="Extrakosten aus anderer Position",
        help="Additional costs from other positions that should be added to this line"
    )

    @api.depends('quantity', 'discount', 'price_unit', 'tax_ids', 'currency_id', 'extra_cost')
    def _compute_totals(self):
        """
        Compute the total amounts including extra costs.
        
        This method extends the standard total computation by:
        1. First calculating the standard amounts (quantity × price - discount + taxes)
        2. Then adding any extra costs to both subtotal and total for product lines only
        
        The extra costs are added to both the untaxed subtotal (price_subtotal) and
        the total amount (price_total), but remain untaxed, meaning they don't affect
        the tax calculations.
        
        Returns:
            None: Updates the line amounts in place
        """
        super(AccountMoveLine, self)._compute_totals()

        for line in self:
            if line.display_type != 'product':
                continue

            if line.extra_cost:
                line.price_subtotal += line.extra_cost
                line.price_total += line.extra_cost
