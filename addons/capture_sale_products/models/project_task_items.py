# -*- coding: utf-8 -*-
from odoo import models, fields

class ProjectTaskItems(models.Model):
    _name = 'project.task.items'
    _description = 'Parsed Positions for Project Task'
    _order = 'z_position, id'

    z_position = fields.Integer('Position', required=True, default=0, index=True)
    name = fields.Char('Name', required=True)
    z_description = fields.Text('Description')
    z_drawing_number = fields.Char('Drawing Number')
    z_index = fields.Char('Index')
    z_material_certificate = fields.Char('Material Certificate')
    z_customer_article_number = fields.Char('Customer Article Number')
    z_quantity = fields.Float('Quantity', default=0.0)
    z_delivery_date = fields.Date('Delivery Date')

    z_task_id = fields.Many2one(
        'project.task',
        string='Project Task',
        required=True,
        ondelete='cascade'
    )
