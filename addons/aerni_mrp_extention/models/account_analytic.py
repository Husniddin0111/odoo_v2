from odoo import models, fields


class AccountAnalyticAccount(models.Model):
    _inherit = 'account.analytic.account'

    z_update_workcenter_in_operation = fields.Boolean(
        string="Update workstation in process",
        help="If checked, when a workcenter is changed in planning, ask to update BOM operation's workcenter."
    )
