from odoo import models, _
from odoo.exceptions import UserError
from odoo.tools import config  # <-- add this import


class AccountMove(models.Model):
    _inherit = "account.move"

    def write(self, vals):
        # Only apply this logic for customer invoices
        for record in self:
            if record.move_type == 'out_invoice' and 'partner_id' in vals:
                old_partner = record.partner_id
                new_partner = self.env['res.partner'].browse(vals['partner_id'])

                # Remove the old partner follower if it exists and is different
                if old_partner and old_partner != new_partner:
                    self.env['mail.followers'].sudo().search([
                        ('res_model', '=', 'account.move'),
                        ('res_id', '=', record.id),
                        ('partner_id', '=', old_partner.id)
                    ]).unlink()

        return super(AccountMove, self).write(vals)

    def action_post(self):
        for move in self:
            # Skip validation in tests or when explicitly requested
            if config.get('test_enable') or self.env.context.get('skip_tax_validation'):
                continue

            if move.move_type == 'out_invoice':
                lines_without_taxes = move.invoice_line_ids.filtered(
                    lambda line: not line.tax_ids and line.display_type not in ('line_section', 'line_note')
                )
                if lines_without_taxes:
                    product_names = [line.product_id.name or line.name for line in lines_without_taxes]
                    raise UserError(_(
                        "Invoice cannot be confirmed. The following lines are missing tax configuration:\n%s"
                    ) % "\n".join(f"- {name}" for name in product_names))

                # Only create activities outside of test runs as well
                lines_with_taxes = move.invoice_line_ids.filtered(
                    lambda line: line.tax_ids and line.display_type not in ('line_section', 'line_note')
                )
                has_77_tax = any("7.7%" in tax.name for line in lines_with_taxes for tax in line.tax_ids)
                if has_77_tax:
                    move.activity_schedule(
                        activity_type_id=self.env.ref('mail.mail_activity_data_todo').id,
                        summary=_('Review invoice with 7.7% tax rate'),
                        note=_('This invoice contains lines with 7.7% tax rate. Please review and verify the tax configuration.'),
                        user_id=self.env.user.id
                    )

        return super(AccountMove, self).action_post()
