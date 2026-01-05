from odoo import models, fields
from datetime import datetime
import io
import base64
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment
from markupsafe import Markup


class ProjectProject(models.Model):
    _inherit = 'project.project'

    time_report_attachment_ids = fields.Many2many(
        'ir.attachment', string="Zeiterfassungsdateien")

    def _get_relevant_sale_orders(self):
        sale_orders_arr = []
        SaleOrder = self.env['sale.order'].sudo()

        # Example 1: via analytic account (if linked)
        if self.analytic_account_id:
            analytic_lines = self.env['account.analytic.line'].sudo().search([
                ('account_id', '=', self.analytic_account_id.id),
                ('x_sale_order', '=', self.x_sale_order_id.id)
            ])
            sale_orders_arr += analytic_lines.mapped('x_sale_order')

        # Example 2: via tasks (if tasks have sale_order field)
        tasks = self.env['project.task'].sudo().search([
            ('project_id', '=', self.id),
            ('x_sale_order_id', '=', self.x_sale_order_id.id)
        ])
        sale_orders_arr += tasks.mapped('x_sale_order_id')

        # Remove duplicates
        sale_orders_arr = list(set(sale_orders_arr))

        # Apply the "Rahmenauftrag" logic (your provided snippet)
        sale_orders_full = []
        for sale_order in sale_orders_arr:
            sale_orders_full.append(sale_order)
            if sale_order.x_studio_rahmenauftrag:
                rahmenauftrag = sale_order.x_studio_rahmenauftrag
                sale_orders_new = SaleOrder.search([
                    '|', '|',
                    ('id', '=', sale_order.id),
                    ('id', '=', rahmenauftrag.id),
                    ('x_studio_rahmenauftrag', '=', rahmenauftrag.id)
                ])
                for so_new in sale_orders_new:
                    if so_new not in sale_orders_full:
                        sale_orders_full.append(so_new)

        return list(set(sale_orders_full))

    def _get_time_entries(self, sale_orders):
        sale_order_ids = [so.id for so in sale_orders]

        # Collect entries from various models
        productivity_times = self.env['x_productivity_times'].search([('x_saleorder', 'in', sale_order_ids)])
        machine_times = self.env['x_machine_time_tracking'].search([('x_saleorder', 'in', sale_order_ids)])

        return {
            'productivity': productivity_times,
            'machine': machine_times,
        }

    def _create_time_report_excel(self, time_entries):
        """
        Generates an Excel time report structured as:
        - Project Manager (Engineering dept)
        - Assembly Hours (Steam dept)
        - Internal Production Hours (all)
        """
        wb = Workbook()
        ws = wb.active
        ws.title = "Zeitbericht"

        # === HEADER ===
        title = f"{self.name} - {datetime.now().strftime('%m-%d-%Y')}"
        subtitle = ("Dies ist ein automatisch erstellter Bericht basierend auf den aktuellen Daten in unserem System. "
                    "Änderungen und Korrekturen sind vorbehalten.")

        ws.merge_cells("A1:C1")
        ws["A1"].value = title
        ws["A1"].font = Font(size=16, bold=True)
        ws["A1"].alignment = Alignment(horizontal="center")
        ws.merge_cells("A2:C2")
        ws["A2"].value = subtitle
        ws["A2"].font = Font(size=10, italic=True)
        ws["A2"].alignment = Alignment(horizontal="center", wrap_text=True)

        # === Adjust Row Heights ===
        ws.row_dimensions[1].height = 30  # Height for title row
        ws.row_dimensions[2].height = 40  # Height for subtitle row

        current_row = 4

        def add_section(section_title, entries, start_row):
            """Helper function to add a section with data"""
            if not entries:
                return start_row  # Skip if empty

            ws.merge_cells(start_row=start_row, start_column=1, end_row=start_row, end_column=3)
            sec_cell = ws.cell(row=start_row, column=1, value=section_title)
            sec_cell.font = Font(size=12, bold=True)
            sec_cell.alignment = Alignment(horizontal="center")

            headers = ["Datum", "Mitarbeiter", "Stunden"]
            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=start_row + 1, column=col, value=header)
                cell.font = Font(bold=True)
                cell.alignment = Alignment(horizontal="center")

            # Group entries by (date, employee)
            grouped = {}
            for e in entries:
                # Extract date (try common fields)
                date = getattr(e, 'x_date', getattr(e, 'date', getattr(e, 'x_start', False)))
                if not date:
                    continue
                date = date.date() if hasattr(date, 'date') else date

                emp = e.x_employee.name or "Unbekannt"

                # Extract hours (try multiple possible fields)
                hours = (
                        getattr(e, 'x_duration_hour', None)
                        or getattr(e, 'x_duration', None)
                        or 0
                )

                grouped[(date, emp)] = grouped.get((date, emp), 0) + hours

            row = start_row + 2
            for (date, emp), total in sorted(grouped.items(), key=lambda x: (x[0][0], x[0][1])):
                ws.cell(row=row, column=1, value=date.strftime('%Y-%m-%d'))
                ws.cell(row=row, column=2, value=emp)
                ws.cell(row=row, column=3, value=round(total, 2))
                row += 1

            return row + 2

        # === PREPARE ENTRIES ===
        all_entries = list(time_entries['productivity']) + list(time_entries['machine'])
        engineering_entries = [e for e in all_entries if e.x_employee.department_id.name == "Engineering"]
        steam_entries = [e for e in all_entries if e.x_employee.department_id.name == "Dampf"]

        # === ADD SECTIONS ===
        current_row = add_section("Projektleiter", engineering_entries, current_row)
        current_row = add_section("Montagestunden", steam_entries, current_row)
        current_row = add_section("Interne Fertigungsstunden", all_entries, current_row)

        # === STYLE ===
        for col in ["A", "B", "C"]:
            ws.column_dimensions[col].width = 25

        # === SAVE TO STREAM ===
        file_stream = io.BytesIO()
        wb.save(file_stream)
        file_stream.seek(0)
        return file_stream

    def action_generate_time_statement(self):
        sale_orders = self._get_relevant_sale_orders()
        time_entries = self._get_time_entries(sale_orders)
        report_file = self._create_time_report_excel(time_entries)

        if any([
            time_entries['productivity'],
            time_entries['machine']
        ]):

            filename = f"Zeitauszug Aerni AG {self.name}.xlsx"

            attachment = self.env['ir.attachment'].create({
                'name': filename,
                'type': 'binary',
                'datas': base64.b64encode(report_file.getvalue()),
                'res_model': 'project.project',
                'res_id': self.id,
                'mimetype': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            })

            self.time_report_attachment_ids = [(4, attachment.id)]
            self.message_post(
                body=Markup(f"Zeitbericht erstellt und angehängt: <b>{filename}</b>"),
                attachment_ids=[attachment.id]
            )
        else:
            self.message_post(body="Für dieses Projekt wurden keine Zeiteinträge gefunden.")
