from odoo import models, fields, api
from datetime import timedelta



class ProjectTask(models.Model):
    _inherit = 'project.task'

    time_report_attachment_ids = fields.Many2many(
        'ir.attachment', string="Time Report Files")

    def update_date_end(self, stage_id):
        """
        Update the `date_end` field based on the task's project and stage.

        This method overrides the default `update_date_end` behavior only for specific projects:
        - Produktion (`project_project_14_3b7fc71c`)
        - CNC-Technik (`project_project_7_bc5e5533`)

        If the task does not belong to one of these projects, it falls back to the original implementation.

        For the specified projects:
        - If the stage is folded, the `date_end` is set to the current datetime (if not already set).
        - If the stage is not folded, the existing `date_end` is retained.

        Args:
            stage_id (int): The ID of the task's new stage.

        Returns:
            dict: A dictionary with the updated `date_end` value.
        """
        if self.project_id.id not in [self.env.ref('__export__.project_project_14_3b7fc71c').id, self.env.ref('__export__.project_project_7_bc5e5533').id]:
            return super().update_date_end(stage_id)

        project_task_type = self.env['project.task.type'].browse(stage_id)
        if project_task_type.fold:
            return {'date_end': self.date_end or fields.Datetime.now()}
        return {'date_end': self.date_end}

    def _get_next_wednesday(self):
        """Berechnet das Datum des nächsten Mittwochs"""
        today = fields.Date.today()
        current_weekday = today.weekday()
        # weekday(): Montag=0, Dienstag=1, Mittwoch=2, ..., Sonntag=6
        days_until_wednesday = (2 - current_weekday) % 7
        if days_until_wednesday == 0:  # Heute ist Mittwoch
            days_until_wednesday = 7  # Nächsten Mittwoch
        return today + timedelta(days=days_until_wednesday)

    def create_activity(self, note, summary):
        """
        Erstellt Mail-Aktivitäten für Benutzer aus den Partnern.
        Setzt die Fälligkeit auf den nächsten Mittwoch.
        
        Args:
            note (str): Die Notiz für die Aktivität
            summary (str): Die Zusammenfassung der Aktivität
        """
        # Prüfe auf bestehende Aktivitäten mit gleicher Summary
        existing_activity = self.env['mail.activity'].search([
            ('res_id', '=', self.id),
            ('res_model', '=', "project.task"),
            ('summary', '=', summary)
        ], limit=1)
        
        # Nur erstellen, wenn noch keine Aktivität mit dieser Summary existiert
        if not existing_activity:
            model_id = self.env['ir.model']._get("project.task").id
            next_wednesday = self._get_next_wednesday()

            # Aktivität für User aus den Partnern erstellen
            for partner in self.user_ids.mapped("partner_id"):
                user = partner.user_ids[:1]
                if user:
                    self.env['mail.activity'].create({
                        'res_id': self.id,
                        'res_model': "project.task",
                        'res_model_id': model_id,
                        'user_id': user.id, 
                        'note': note,
                        'summary': summary,
                        'activity_type_id': 4,
                        'date_deadline': next_wednesday,
                    })

    def write(self, vals):
        res = super(ProjectTask, self).write(vals)
        stage_changed = 'stage_id' in vals
        
        if stage_changed:
            summary = "Das Ticket ist jetzt im Test System"
            note = 'Bitte prüfe ob deine Änderungen so umgesetzt wurden wie gewünscht. Den Testserver findest du hier: <a href="https://aerni-ag-develop-25088851.dev.odoo.com" target="_blank">https://aerni-ag-develop-25088851.dev.odoo.com</a>'

            for record in self:
                current_stage_id = record.stage_id.id if record.stage_id else False
                is_active = record.active

                if current_stage_id == 991 and is_active:
                    record.create_activity(note, summary)
        
        return res


    def message_subscribe(self, partner_ids=None, subtype_ids=None):
        """
        Prevent auto-subscribing blocked followers for project tasks.
        """
        if not partner_ids:
            return super().message_subscribe(partner_ids, subtype_ids)

        TaskBlock = self.env["task.follower.block"].sudo()

        filtered_partners = []
        for pid in partner_ids:
            blocked = TaskBlock.search([
                ('partner_id', '=', pid),
                ('task_id', 'in', self.ids),
            ], limit=1)

            if not blocked:
                filtered_partners.append(pid)

        if not filtered_partners:
            return []

        return super().message_subscribe(filtered_partners, subtype_ids)