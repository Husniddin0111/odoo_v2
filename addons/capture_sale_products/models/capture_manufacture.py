# -*- coding: utf-8 -*-
from odoo import models, fields

class CaptureManufactureStep(models.Model):
    _name = "capture.manufacture.step"
    _description = "Temporary manufacture step linked to capture.product / project.task"
    _order = "sequence, id"  
    
    z_task_id = fields.Many2one('project.task', string='Project Task', ondelete='cascade', index=True)
    z_capture_id = fields.Many2one('capture.product', string='Capture Product', ondelete='cascade', index=True)
    
    sequence = fields.Integer(string='Sequence', default=10)
    name = fields.Char('Operation', required=True)
    workcenter_id = fields.Many2one('mrp.workcenter', string='Workcenter')
    duration = fields.Float('Duration (minutes)')
    is_fixed = fields.Boolean('Fixed')
    
    z_name = fields.Char(related='name', string='Operation (Legacy)', store=False, readonly=False)
