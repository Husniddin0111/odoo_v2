from odoo import models, _
from odoo.exceptions import UserError
from datetime import timedelta


class PlanningSlot(models.Model):
    _inherit = 'planning.slot'

    def write(self, vals):
        res = super(PlanningSlot, self).write(vals)

        # Pre-fetch public holidays once (not inside the loop)
        public_leaves = self.env['resource.calendar.leaves'].search([
            ('resource_id', '=', False)
        ])

        for record in self:
            end_datetime = record.end_datetime
            start_datetime = record.start_datetime

            # Skip invalid or multi-day records
            if not end_datetime:
                continue
            if start_datetime and end_datetime.weekday() != 6 and (end_datetime.date() - start_datetime.date()) > timedelta(days=1):
                continue

            end_date = end_datetime.date()
            is_sunday = end_datetime.weekday() == 6

            # Check for public holiday (compare by date)
            is_holiday = any(
                leave.date_from.date() <= end_date <= leave.date_to.date()
                for leave in public_leaves
            )

            # Raise warning if it's a Sunday or public holiday
            if is_sunday or is_holiday:
                raise UserError(_(
                    "Hast Du eine behördliche Bewilligung für die Sonn- und Feiertagsarbeit?"
                ))

        return res
