from odoo import models


class SaleOrderLine(models.Model):

    _inherit = "sale.order.line"

    def write(self, vals):
        res = super(SaleOrderLine, self).write(vals)
        if self.order_id.is_apply_discount_all_lines and "check_discount" not in self._context:
            print(self._context)
            lines = self.env['sale.order.line'].search([('order_id', '=', self.order_id.id)])
            for line in lines:
                line.with_context(check_discount=True).write({
                    'discount': self.discount
                })
            print(lines)
        return res
