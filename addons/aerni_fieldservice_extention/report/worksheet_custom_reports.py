from collections import defaultdict
from odoo import models, api

class ReportIndustryFsmReportWorksheetCustom(models.AbstractModel):
    _inherit = 'report.industry_fsm_report.worksheet_custom'

    @api.model
    def _get_report_values(self, docids, data=None):
        report_values = super(ReportIndustryFsmReportWorksheetCustom, self)._get_report_values(docids, data)
        timesheet_summary_map = {}

        for task in report_values['docs']:
            summary = defaultdict(lambda: {'hours': 0.0, 'desc': ''})
            all_lines = list(task.timesheet_ids)

            # Include child tasks recursively
            def collect_timesheets(sub_task):
                lines = list(sub_task.timesheet_ids)
                for child in sub_task.child_ids:
                    lines += collect_timesheets(child)
                return lines

            for sub_task in task.child_ids:
                all_lines += collect_timesheets(sub_task)

            # Group by employee and date
            for line in all_lines:
                key = (line.employee_id.name, line.date)
                summary[key]['hours'] += line.unit_amount
                if not summary[key]['desc']:
                    summary[key]['desc'] = line.name

            # Round total hours per employee/date UP to nearest 0.25 hour
            for key in summary:
                summary[key]['hours'] = summary[key]['hours']

            timesheet_summary_map[task.id] = summary

        report_values['timesheet_summary_map'] = timesheet_summary_map
        return report_values
