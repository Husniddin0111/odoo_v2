from odoo import models, fields, api
from datetime import timedelta, date


class HelpdeskTicket(models.Model):
    _inherit = "helpdesk.ticket"

    def to_id(self, object):
        if object:
            return object.id
        else:
            return None

    kanban_state_auto = fields.Selection([
        ('future', 'Future'),
        ('due_soon', 'Approaching Due'),
        ('overdue', 'Overdue')
    ], string="Kanban State", compute="_compute_kanban_state", store=True)

    def _cron_recompute_kanban_state(self):
        tickets = self.search([])
        tickets._compute_kanban_state()

    @api.depends('activity_ids.date_deadline', 'activity_ids.x_throughput_time')
    def _compute_kanban_state(self):
        today = date.today()
        for ticket in self:
            state = 'future'

            for activity in ticket.activity_ids:
                if not activity.date_deadline:
                    continue

                deadline = activity.date_deadline
                start_date = deadline - timedelta(days=activity.x_throughput_time)

                # Highest priority: overdue
                if today > deadline:
                    state = 'overdue'
                    break  # no need to check further
                # Medium priority: within throughput period
                elif start_date <= today <= deadline:
                    # only upgrade to due_soon if not already overdue
                    if state != 'overdue':
                        state = 'due_soon'

            ticket.kanban_state_auto = state


    def write(self, vals):
        res = super(HelpdeskTicket, self).write(vals)
        if 'stage_id' in vals:

            user = self.user_id
            if not user:
                user = self.env['res.users'].browse(self.env.user.id)

            if self.stage_id and self.team_id:
                x_helpdesk_activities = self.env['x_helpdesk_activities'].search(
                    [('x_helpdesk_stage', '=', self.stage_id.id), ('x_helpdesk_team', 'in', [self.team_id.id])])
                for x_helpdesk_activity in x_helpdesk_activities:
                    if self.to_id(
                            self.x_company_id) in x_helpdesk_activity.x_company_ids.ids or not x_helpdesk_activity.x_company_ids:
                        all_tags_okay = True
                        tag_okay = True

                        # Freies Feld / Stichwörter
                        if x_helpdesk_activity.x_helpdesk_tags:
                            tag_okay = False
                        if self.tag_ids:
                            for tag in self.tag_ids:
                                if tag.id in x_helpdesk_activity.x_helpdesk_tags.ids:
                                    tag_okay = True
                                    break
                                if tag.id in x_helpdesk_activity.x_helpdesk_tags_exclude.ids:
                                    tag_okay = False
                                    break
                        if tag_okay == False:
                            all_tags_okay = False
                        tag_okay = True

                        # Baugruppe
                        if x_helpdesk_activity.x_helpdesk_module:
                            tag_okay = False
                        if self.x_helpdesk_module:
                            for module in self.x_helpdesk_module:
                                if module.id in x_helpdesk_activity.x_helpdesk_module.ids:
                                    tag_okay = True
                                    break
                                if module.id in x_helpdesk_activity.x_helpdesk_module_exlude.ids:
                                    tag_okay = False
                                    break
                        if tag_okay == False:
                            all_tags_okay = False
                        tag_okay = True

                        # Komponenten
                        if x_helpdesk_activity.x_helpdesk_component:
                            tag_okay = False
                        if self.x_helpdesk_component:
                            for component in self.x_helpdesk_component:
                                if component.id in x_helpdesk_activity.x_helpdesk_component.ids:
                                    tag_okay = True
                                    break
                                if component.id in x_helpdesk_activity.x_helpdesk_component_exclude.ids:
                                    tag_okay = False
                                    break
                        if tag_okay == False:
                            all_tags_okay = False

                        if all_tags_okay == True:
                            role = x_helpdesk_activity.sudo().x_target_role_id.x_responsible.user_id if x_helpdesk_activity.sudo().x_target_role_id.x_responsible.user_id else user
                            existing_mail_activity = self.env['mail.activity'].search(
                                [('x_helpdesk_activity', '=', x_helpdesk_activity.id),
                                 ('res_model', '=', 'helpdesk.ticket'), ('res_id', '=', self.id)])
                            if not existing_mail_activity:
                                self.env['mail.activity'].create({
                                    'res_id': self.id,
                                    'res_model': 'helpdesk.ticket',
                                    'res_model_id': 1179,
                                    'user_id': self.to_id(role),
                                    'note': x_helpdesk_activity.x_note,
                                    'summary': x_helpdesk_activity.x_name,
                                    'activity_type_id': 4,
                                    'date_deadline': fields.Date.today() + timedelta(
                                        days=x_helpdesk_activity.x_lead_time) + timedelta(
                                        days=x_helpdesk_activity.x_throughput_time),
                                    'x_throughput_time': x_helpdesk_activity.x_throughput_time,
                                    'x_helpdesk_activity': x_helpdesk_activity.id,
                                })
        return res
