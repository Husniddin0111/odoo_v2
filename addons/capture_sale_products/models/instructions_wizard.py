# -*- coding: utf-8 -*-

from odoo import models, fields


class CaptureProductInstructionsWizard(models.TransientModel):
    _name = 'capture.product.instructions.wizard'
    _description = 'Instructions Display Wizard'

    z_instructions = fields.Html('Anleitung', readonly=True)
