from odoo import api, models


class PurchaseOrderLine(models.Model):
    """
    Extended Purchase Order Line model that adds extra cost calculation functionality.
    
    This model extends the standard purchase order line to include additional cost
    calculations that are applied on top of the standard pricing. It allows users
    to add extra costs that are not subject to taxes.
    
    Key Features:
    - Extra cost calculation that doesn't affect tax amounts
    - Automatic recalculation of totals when extra costs change
    - Integration with accounting move lines for proper financial tracking
    """
    _inherit = 'purchase.order.line'

    @api.depends('product_qty', 'price_unit', 'taxes_id', 'x_extra_cost_calc', 'discount')
    def _compute_amount(self):
        """
        Compute the total amounts for purchase order lines including extra costs.
        
        This method extends the standard amount calculation by:
        1. First computing the standard amounts (subtotal, total, tax) using the parent method
        2. Then adding any extra costs (x_extra_cost_calc) on top of the computed amounts
        
        The extra costs are treated as untaxed amounts, meaning they:
        - Increase the price_subtotal (untaxed amount)
        - Increase the price_total (total amount including tax)
        - Do not affect the tax calculations
        
        Dependencies:
        - product_qty: Quantity of the product
        - price_unit: Unit price of the product
        - taxes_id: Applied taxes
        - x_extra_cost_calc: Extra cost amount to add
        - discount: Any discount applied to the line
        
        Note: This method automatically recalculates when any of the dependent fields change.
        """
        super()._compute_amount()

        for line in self:
            if not line.display_type and line.x_extra_cost_calc:
                line.price_subtotal += line.x_extra_cost_calc
                line.price_total += line.x_extra_cost_calc

    def _prepare_account_move_line(self, move=False):
        """
        Prepare account move line data including extra cost information.
        
        This method extends the standard account move line preparation to include
        the extra cost field. When a purchase order is confirmed and creates
        accounting entries, this ensures that the extra costs are properly
        recorded in the financial system.
        
        Args:
            move (account.move, optional): The account move record. Defaults to False.
            
        Returns:
            dict: Dictionary containing the prepared move line data with the
                  extra_cost field populated from x_extra_cost_calc.
                  
        Note: This method is called automatically when creating accounting entries
              from purchase orders, ensuring proper financial tracking of extra costs.
        """
        res = super()._prepare_account_move_line(move)
        res['extra_cost'] = self.x_extra_cost_calc
        return res
