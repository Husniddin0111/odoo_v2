# -*- coding: utf-8 -*-

from odoo import models, api
import re
from html import unescape
from datetime import datetime


class MailMessage(models.Model):
    _inherit = 'mail.message'

    @api.model_create_multi
    def create(self, vals_list):
        # Override create to update project task description when messages are posted
        messages = super().create(vals_list)
        
        for message in messages:
            # Only process messages for project tasks that are not notifications
            if (message.model == 'project.task' and                message.res_id and 
                message.body and 
                message.message_type != 'notification'):
                
                task = self.env['project.task'].browse(message.res_id)
                if task.exists():
                    # Clean HTML from message body
                    clean_body = re.sub(r'<[^>]+>', '', message.body or '')
                    clean_body = unescape(clean_body).strip()
                    
                    if clean_body:
                        # Get current timestamp
                        timestamp = datetime.now().strftime('%d.%m.%Y %H:%M')
                        
                        # Format the message entry
                        message_entry = f"\n\n--- Nachricht vom {timestamp} ---\n{clean_body}"
                        
                        # Append to existing description
                        current_description = task.description or ''
                        new_description = current_description + message_entry
                        
                        task.write({'description': new_description})
        
        return messages