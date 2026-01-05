from odoo import models, fields, api, _
from odoo.exceptions import UserError


class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    work_process_ids = fields.Many2many(
        comodel_name='mrp.routing.workcenter',
        string='Work processes',
        compute='_compute_work_process_ids',
        store=False,
    )

    @api.depends('operation_id', 'production_id', 'workcenter_id')
    def _compute_work_process_ids(self):
        """Compute related operations either directly or via reverse mapping"""
        for record in self:
            operations = []

            # If operation_id is directly linked, use only that
            if record.operation_id:
                operations = [record.operation_id.id]
            else:
                # Use reverse mapping to find related operations
                operations = self._reverse_map_operations()

            record.work_process_ids = [(6, 0, operations)]

    def action_update_bom_workcenter(self):
        """Action to update BOM operation's workcenter to match this workorder's workcenter."""
        new_workcenter = self.workcenter_id
        if not new_workcenter:
            raise UserError(_("Workcenter is not set on this workorder."))
        updated = self.apply_workcenter_change_to_operation(new_workcenter)
        return True

    def _reverse_map_operations(self):
        """
        Reverse the logic that combines operations into a wo_reverse_map_operations(rk order.
        Find which BOM operations contributed to this work order.
        """
        if not self.production_id or not self.production_id.bom_id:
            return []

        bom = self.production_id.bom_id
        matched_operations = []
        prev_operation = None

        for operation in bom.operation_ids:
            # Check if this is a setup operation
            is_setup = operation.name in [
                "Rüsten",
                "Material rüsten"
            ]

            # Check if this is a production operation
            is_production = operation.name in [
                "Bearbeiten",
                "komplett anfertigen nach Zeichnung",
                "vorschruppen",
                "kpl. anfertigen nach Begleitkarte + Zchg."
            ]

            if is_setup:
                prev_operation = operation
                continue

            elif is_production:
                # Check if this operation matches the workorder
                if operation.workcenter_id.id != self.workcenter_id.id:
                    # Check if combined with previous operation
                    if (prev_operation and
                            prev_operation.workcenter_id.id == operation.workcenter_id.id and
                            hasattr(prev_operation, 'x_studio_fix') and
                            prev_operation.x_studio_fix):

                        # This is a combined operation - add both
                        if prev_operation.id not in matched_operations:
                            matched_operations.append(prev_operation.id)
                        matched_operations.append(operation.id)
                    else:
                        # Standalone operation
                        matched_operations.append(operation.id)

                prev_operation = None

        return matched_operations

    def _find_bom_operation_for_workorder(self):
        """Try to find BOM operation that corresponds to this workorder.
           Heuristics:
           - If operation_id present -> return it.
           - Else try to find operation in bom where workcenter matches this.workcenter_id
             or name matches similar tokens (best-effort).
        """
        self.ensure_one()
        if self.operation_id:
            return self.operation_id

        return self.work_process_ids

    def apply_workcenter_change_to_operation(self, new_workcenter):
        """Apply the change: set operation.workcenter_id to new_workcenter where applicable.
           Returns True if applied, False otherwise.
        """
        self.ensure_one()
        op = self._find_bom_operation_for_workorder()
        if not op:
            return False
        op.write({'workcenter_id': new_workcenter.id})
        return True
    @api.model
    def has_update_allowed_workcenter(self, record_id, new_workcenter_id):
        """Return True if new workcenter's analytic distribution allows updates."""
        record = self.browse(record_id)
        if not record or not new_workcenter_id:
            return False

        workcenter = self.env['mrp.workcenter'].browse(new_workcenter_id)
        analytic_distribution = workcenter.analytic_distribution or {}

        # Example: check if any analytic account in the distribution has the flag
        analytic_accounts = self.env['account.analytic.account'].browse(
            map(int, analytic_distribution.keys()))
        return any(analytic_accounts.filtered(lambda a: a.z_update_workcenter_in_operation))
