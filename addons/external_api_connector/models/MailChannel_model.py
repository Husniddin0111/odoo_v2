# -*- coding: utf-8 -*-
import requests
from odoo import models, api, fields, _
from odoo.exceptions import ValidationError


class MailChannel(models.Model):
    _inherit = 'mail.channel'

    x_oai_thread_id = fields.Char(
        string='OpenAI Thread ID',
        help='Speichert die Thread-ID für die Kommunikation mit der API.'
    )

    def log(self, message):
        """Writes logs for debugging purposes."""
        _logger = self.env['ir.logging']
        _logger.create({
            'name': 'API Debug Logger',
            'type': 'server',
            'dbname': self.env.cr.dbname,
            'message': str(message),
        })

    @api.model
    def process_new_message(self):
        """
        Process a newly created message.
        Triggered by an automated action.
        """
        # Execute the desired logic
        self.env['mail.channel'].handle_discuss_channel_message(self)

    def fetch_api_data(self, url):
        """Fetch data from an external API."""
        self.log(f"API Request URL: {url}")

        try:
            response = requests.get(url, verify=False)
            response.raise_for_status()
            return response.text
        except requests.exceptions.RequestException as e:
            self.log(f"API Request failed: {e}")
            raise ValidationError(_("Verbindung zur API fehlgeschlagen: %s") % e)

    @api.model
    def handle_discuss_channel_message(self, record):
        """Handles messages for the discuss channels."""
        log_value = None
        odoo_bot_user_id = ""
        base_url = self.env['ir.config_parameter'].get_param('web.base.url') or ''

        message = record  # Using record as input

        if (
                message.model == "discuss.channel"
                and message.display_name
                and ("Bot" in message.display_name or "bot" in message.display_name or "API" in message.display_name)
                and not (record.create_uid and record.create_uid.x_bot)
        ):
            log_value = "KPXYZ1"

            # Adjust base URL logic
            if "test" not in base_url:
                base_url = self.env['ir.config_parameter'].get_param('mail.catchall.domain', '')

            odoo_db_name = base_url.replace("https://", "").replace(".odoo.com", "")

            mail_channel = self.env['mail.channel'].search([('message_ids', 'in', message.id)], limit=1)
            if mail_channel:
                log_value = "KPXYZ2"

                for member in mail_channel.channel_member_ids:
                    partner = member.partner_id
                    if partner and ("Bot" in partner.name or "bot" in partner.name):
                        bot_user = self.env['res.users'].search(
                            [('partner_id', '=', member.partner_id.id)], limit=1
                        )
                        if not bot_user:
                            bot_user = self.env['res.users'].search(
                                [
                                    ('partner_id', '=', member.partner_id.id),
                                    ('active', '=', False),
                                ],
                                limit=1,
                            )
                        if bot_user.x_bot:
                            odoo_bot_user_id = bot_user.id

            # Define API Endpoint
            if "AIBo" in message.display_name or "-bot" in message.display_name:
                ip = "aerni.app.n8n.cloud/webhook/teams_chat_test"
            else:
                ip = "82.165.177.220"
                port = "8080"

            body_string = (
                str(record.body)
                .replace("<p>", "")
                .replace("</p>", "")
                .replace(" ", "")
            )

            # Reset thread if command is "New"
            if body_string in ["Neu", "neu", "New", "new"]:
                log_value = "KPXYZ3"
                if mail_channel.x_oai_thread_id:
                    mail_channel.write({'x_oai_thread_id': None})

            elif body_string in ["context", "Context", "kontext", "Kontext"]:
                log_value = "KPXYZ4"

                url = f"https://{ip}?"
                url += f"&odoo_message_id={record.id}"
                if odoo_bot_user_id:
                    url += f"&odoo_bot_user_id={odoo_bot_user_id}"
                if odoo_db_name:
                    url += f"&odoo_db_name={odoo_db_name}"
                if mail_channel.x_oai_thread_id:
                    url += f"&thread_id={mail_channel.x_oai_thread_id}"

                try:
                    response = self.fetch_api_data(url)
                    self.log(response)
                except Exception as e:
                    if "Connection timed out" in str(e):
                        self.log("Konnte keine Verbindung herstellen.")

                mail_channel.write({'x_oai_thread_id': None})

            else:
                log_value = "KPXYZ5"

                url = f"https://{ip}?"
                url += f"&odoo_message_id={record.id}"
                if odoo_bot_user_id:
                    url += f"&odoo_bot_user_id={odoo_bot_user_id}"
                if odoo_db_name:
                    url += f"&odoo_db_name={odoo_db_name}"
                if mail_channel.x_oai_thread_id:
                    url += f"&thread_id={mail_channel.x_oai_thread_id}"
                company = self.env.company
                if company:
                    url += f"&company_id={company.id}"

                try:
                    response = self.fetch_api_data(url)
                    self.log(response)
                except Exception as e:
                    if "Connection timed out" in str(e):
                        self.log("Konnte keine Verbindung herstellen.")