from odoo import api, models
from odoo.tools import formatLang


class AccountMove(models.Model):
    _inherit = 'account.move'

    @api.depends_context('lang')
    @api.depends(
        'invoice_line_ids.currency_rate',
        'invoice_line_ids.tax_base_amount',
        'invoice_line_ids.tax_line_id',
        'invoice_line_ids.price_total',
        'invoice_line_ids.price_subtotal',
        'invoice_line_ids.extra_cost',
        'invoice_payment_term_id',
        'partner_id',
        'currency_id',
    )
    def _compute_tax_totals(self):
        """Compute and customize tax totals for invoices with extra cost handling.
        
        This method extends the standard Odoo tax computation by:
        1. First calling the base implementation to get standard tax calculations
        2. Then applying custom adjustments for invoices with extra costs
        
        The custom logic specifically:
        - Only processes invoices (not receipts or other document types)
        - Calculates untaxed amounts based on extra costs from invoice lines
        - Recomputes tax amounts using a custom formula that accounts for extra costs
        - Updates the tax_totals dictionary with both raw amounts and formatted currency strings
        
        Key modifications to tax_totals:
        - amount_untaxed: Set to the sum of price_subtotal from all lines
        - amount_total: Untaxed amount plus calculated tax amount
        - formatted_amount_untaxed: Human-readable untaxed amount with currency symbol
        - formatted_amount_total: Human-readable total amount with currency symbol
        - subtotals[0]: Updates the first subtotal entry with new amounts
        
        Returns:
            None: Modifies the tax_totals field directly on each move record
            
        Note:
            This method only affects invoices and will skip other document types.
            Extra costs are handled as part of the tax calculation to ensure
            proper financial reporting and compliance.
        """
        super(AccountMove, self)._compute_tax_totals()

        for move in self:
            if not move.is_invoice(include_receipts=True):
                continue
            if not move.tax_totals:
                continue

            extra_cost_total = sum(line.price_subtotal for line in move.line_ids)
            tax_amount_total = sum(
                line.price_total - (line.price_subtotal - line.extra_cost)
                for line in move.line_ids
            )
            if extra_cost_total:
                move.tax_totals['amount_untaxed'] = extra_cost_total
                move.tax_totals['formatted_amount_untaxed'] = formatLang(self.env, extra_cost_total,
                                                                         currency_obj=move.currency_id)
                total_with_tax = extra_cost_total + tax_amount_total
                move.tax_totals['amount_total'] = total_with_tax
                move.tax_totals['formatted_amount_total'] = formatLang(self.env, total_with_tax,
                                                                       currency_obj=move.currency_id)

                if move.tax_totals.get('subtotals'):
                    move.tax_totals['subtotals'][0].update({
                        'amount': extra_cost_total,
                        'formatted_amount': formatLang(self.env, extra_cost_total, currency_obj=move.currency_id)
                    })
