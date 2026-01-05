from odoo import models, api


class MailComposeMessage(models.TransientModel):
    _inherit = 'mail.compose.message'

    @api.depends('composition_mode', 'model', 'parent_id', 'res_domain',
                 'res_ids', 'template_id')
    def _compute_partner_ids(self):
        # Call the original compute method first
        super()._compute_partner_ids()

        for composer in self:
            active_model = composer._context.get('active_model') or composer._context.get('res_model')
            active_id = composer._context.get('active_id') or composer._context.get('res_id')
            if active_model == "project.task" and active_id:
                TaskBlock = self.env["task.follower.block"].sudo()
                blocked_partner_ids = TaskBlock.search([('task_id', '=', active_id)]).mapped('partner_id').ids

                composer.partner_ids = composer.partner_ids.filtered(
                    lambda p: getattr(p, '_origin',
                                      None) and p._origin.id not in blocked_partner_ids or p.id and p.id not in blocked_partner_ids
                )