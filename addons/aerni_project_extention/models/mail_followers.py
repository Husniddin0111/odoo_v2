from odoo import models


class MailFollowers(models.Model):
    _inherit = "mail.followers"

    def unlink(self):
        """
        When a follower is removed manually *for a task*, block re-adding.
        """
        TaskBlock = self.env["task.follower.block"]
        for follower in self:
            if follower.res_model == "project.task":
                # create block entry if not exists
                TaskBlock.sudo().create({
                    "partner_id": follower.partner_id.id,
                    "task_id": follower.res_id,
                })
        return super().unlink()