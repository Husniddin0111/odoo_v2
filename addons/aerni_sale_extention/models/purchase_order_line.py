from odoo import models


class PurchaseOrderLine(models.Model):

    _inherit = "purchase.order.line"

    def write(self, vals):
        res = super(PurchaseOrderLine, self).write(vals)
        if self.order_id.is_apply_discount_all_lines and "check_discount" not in self._context:
            print(self._context)
            lines = self.env['purchase.order.line'].search([('order_id', '=', self.order_id.id)])
            for line in lines:
                line.with_context(check_discount=True).write({
                    'discount': self.discount
                })
            print(lines)
        return res
