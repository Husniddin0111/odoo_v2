from odoo import models, fields

class ProjectTaskFollowerBlock(models.Model):
    _name = "task.follower.block"
    _description = "Block auto re-adding followers to tasks"

    partner_id = fields.Many2one("res.partner", required=True)
    task_id = fields.Many2one("project.task", required=True)