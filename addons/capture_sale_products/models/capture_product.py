# -*- coding: utf-8 -*-
import time
import requests
import base64
import logging
import json
import re
from datetime import datetime, date
from odoo import models, fields, api, _
from odoo.exceptions import UserError
from ..utils.network_client import NetworkClient

_logger = logging.getLogger(__name__)


class CaptureProduct(models.Model):
    _name = 'capture.product'
    _description = _('Produkterfassung Verkauf')
    _order = 'create_date desc'
    _inherit = ['mail.thread']

    z_name = fields.Char(_('Name'), required=True, default=_('New'))

    z_drawing_number = fields.Char(string=_("Zeichnungsnummer"))
    z_quantity = fields.Float(string=_("Menge"), default=1.0)
    z_delivery_date = fields.Date(string=_("Lieferdatum"))

    z_attachment_type = fields.Selection(
        related='z_attachment_id.z_attachment_type',
        string='Attachment Type',
        store=True,
        readonly=True
    )

    z_company_id = fields.Many2one(
        'res.company',
        string=_('Company'),
        default=lambda self: self.env.company,
        required=True
    )

    z_partner_id = fields.Many2one(
        'res.partner',
        string=_('Kunde'),
        required=True
    )

    z_state = fields.Selection([
        ('new', _('Neu')),
        ('in_progress', _('In Arbeit')),
        ('done', _('Texterkennung abgeschlossen')),
        ('target_created', _('Ziel angelegt')),
        ('cancel', _('Abgebrochen')),
    ], string=_('Status'), default='new', tracking=True)

    z_attachment_id = fields.Many2one('ir.attachment', string=_('Anhang'))
    z_attachment_datas = fields.Binary(
        string=_('Anhang Daten'),
        attachment=True,
        help=_('Upload file directly or linked to attachment record')
    )
    z_attachment_filename = fields.Char(
        string=_('Filename'),
        help=_('Filename for direct binary upload')
    )

    # Parseur
    z_parseur_document_id = fields.Char(
        string=_('Parseur Document ID'),
        help=_('Document ID returned by Parseur API')
    )
    z_parseur_response_data = fields.Text(
        string=_('Parseur Response Data'),
        readonly=True,
        help=_('Full response data from Parseur API for analysis')
    )

    # Display field to show attachment status
    z_anhang_status = fields.Char(
        string=_('Attachment Status'),
        compute='_compute_attachment_status',
        readonly=True
    )

    z_capture_product_items = fields.One2many(
        'capture.product.items',
        'z_capture_product_id',
        string=_('Produkterfassung Verkauf Positionen')
    )

    z_task_id = fields.Many2one(
        'project.task',
        string=_('Aufgabe'),
        index=True,
        ondelete='cascade',
        readonly=True
    )

    # connect with BOM
    z_bom_id = fields.Many2one(
        'mrp.bom',
        string='Stückliste',
        readonly=True,
        ondelete='set null',
        help=_("Automatisch generierte Stückliste für dieses Produkt")
    )

    # Manufacture steps
    z_manufacture_step_ids = fields.One2many(
        'capture.manufacture.step',
        'z_capture_id',
        string=_('Fertigungsschritte')
    )

    z_anhang_name = fields.Char(string=_('Attachment'), related='z_attachment_id.name', readonly=True)
    z_items_count = fields.Integer(string=_('Positions'), compute='_compute_items_info', store=True)
    z_total_quantity = fields.Float(string=_('Total Quantity'), compute='_compute_items_info', store=True)

    # --- existing fields kept; add these two:
    z_parent_capture_id = fields.Many2one(
        'capture.product', string='Parent Capture', index=True, ondelete='set null'
    )
    z_is_subassembly = fields.Boolean(
        string='Is Subassembly', default=False
    )
    
    z_target_product = fields.Many2one(
        'product.product',
        string='Zielprodukt'
    )

    def _sanitize_selection_value_for_field(self, model_name, field_name, value):
        # Return a valid selection value for model_name.field_name.
        # If value is invalid, return 'unknown' if available else the first allowed value else False.
        
        if not value:
            return False
        # if model_name not present or wrong, return False so caller can fallback
        if model_name not in self.env:
            return False
        Model = self.env[model_name]
        field = Model._fields.get(field_name)
        if not field:
            return False  # <--- IMPORTANT: return False instead of value
        try:
            sel = field.selection(self.env) if callable(field.selection) else field.selection
        except Exception:
            sel = field.selection
        # sel could be list of tuples [('a','A'),...]
        allowed = [s[0] for s in sel if isinstance(s, (list, tuple))]
        if value in allowed:
            return value
        if 'unknown' in allowed:
            return 'unknown'
        return allowed[0] if allowed else False

    def action_create_products(self):
        # Updated logic:
        # - For each capture.product item: if a product already exists (by z_product_id or by matching drawing/customer code/name),
        # link it and do NOT create a z_cad_import_processing record for it.
        # - Only create z_cad_import_processing records for items that do NOT have a product.
        # - After create_product_from_cad_import() runs, try to match created z_cad_import_processing records to items
        # (by z_odoo_default_code or z_object) and write the created product on the original item.

        ZCad = self.env['z_cad_import_processing']
        created_records = ZCad.browse()
        ItemModel = self.env['capture.product.items']
        ProductProduct = self.env['product.product']
        ProductTemplate = self.env['product.template']

        # helper: try to find existing product for an item (returns product.product or False)
        def _find_existing_product_for_item(item):
            # 1) if item already linked
            if getattr(item, 'z_product_id', False):
                return item.z_product_id
            # 2) search by customer article number
            if getattr(item, 'z_customer_article_number', False):
                prod = ProductProduct.search([
                    ('default_code', '=', item.z_customer_article_number),
                    '|', ('company_id', '=', self.z_company_id.id), ('company_id', '=', False)
                ], limit=1)
                if prod:
                    return prod
            # 3) search by drawing number
            if getattr(item, 'z_drawing_number', False):
                prod = ProductProduct.search([
                    ('default_code', '=', item.z_drawing_number),
                    '|', ('company_id', '=', self.z_company_id.id), ('company_id', '=', False)
                ], limit=1)
                if prod:
                    return prod
            # 4) try by product.template custom field (x_studio_zeichnungsnummer) or by name fuzzy
            if getattr(item, 'z_drawing_number', False) and 'x_studio_zeichnungsnummer' in ProductTemplate._fields:
                tmpl = ProductTemplate.search([('x_studio_zeichnungsnummer', '=', item.z_drawing_number)], limit=1)
                if tmpl:
                    return tmpl.product_variant_id
            if item.name:
                prod = ProductProduct.search([('name', 'ilike', item.name)], limit=1)
                if prod:
                    return prod
            return False

        # Map of item id -> indicator whether we created a z_cad_import_processing for it
        item_to_zcad = {}

        # First pass: for each item, link existing product if found; otherwise create z_cad_import_processing
        for rec in self:
            for item in rec.z_capture_product_items:
                # Skip if no meaningful item (defensive)
                if not getattr(item, 'id', False):
                    continue

                existing_prod = _find_existing_product_for_item(item)
                if existing_prod:
                    try:
                        item.write({'z_product_id': existing_prod.id})
                    except Exception:
                        _logger.exception("Failed to link existing product to item %s", item.id)
                    item_to_zcad[item.id] = False
                    continue  # don't create ZCad record for this item

                # Build object_value and default_code as before
                if getattr(item, 'z_index', False):
                    object_value = str(item.z_index)
                elif getattr(item, 'z_drawing_number', False):
                    object_value = str(item.z_drawing_number)
                else:
                    object_value = f"CAP{rec.id}.P{(item.z_position or 0)}"

                default_code = item.z_drawing_number or item.z_customer_article_number or False

                vals = {
                    'z_description': item.name or item.z_description or rec.z_name or 'Unknown',
                    'z_drawing_number': item.z_drawing_number or False,
                    'z_quantity': float(item.z_quantity or 1.0),
                    'z_object': object_value,
                    'z_odoo_default_code': default_code,
                    # keep any other fields needed by your create_product flow
                }

                try:
                    new_rec = ZCad.create(vals)
                    created_records |= new_rec
                    item_to_zcad[item.id] = new_rec.id
                    # copy attachment if present (as original code)
                    if getattr(rec, 'z_attachment_id', False):
                        att = rec.z_attachment_id
                        try:
                            self.env['ir.attachment'].create({
                                'name': att.name,
                                'datas': att.datas,
                                'datas_fname': att.datas_fname or att.name,
                                'mimetype': att.mimetype,
                                'res_model': 'z_cad_import_processing',
                                'res_id': new_rec.id,
                            })
                        except Exception as e:
                            _logger.exception("Failed to copy attachment to z_cad_import_processing: %s", e)
                except Exception as e:
                    _logger.exception("Failed to create z_cad_import_processing for item %s: %s", getattr(item, 'id', '?'), e)
                    item_to_zcad[item.id] = False

        if not created_records:
            # If no ZCad created because all items already had products
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('No CAD records'),
                    'message': _('No z_cad_import_processing records could be created. All items already have linked products.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }

        # Determine safe_choice as your existing logic (keep as-is)
        # ... (existing code to compute safe_choice) ...
        # For brevity, reuse your existing block for determining safe_choice here.
        safe_choice = False
        try:
            PField = self.env['product.template']._fields.get('z_welding_feasibility_status')
            allowed_values = []
            if PField:
                try:
                    sel = PField.selection(self.env) if callable(PField.selection) else PField.selection
                except Exception:
                    sel = PField.selection
                allowed_values = [s[0] for s in sel if isinstance(s, (list, tuple))]
            if 'unknown' in allowed_values:
                safe_choice = 'unknown'
            elif allowed_values:
                safe_choice = allowed_values[0]
            else:
                safe_choice = False
        except Exception as e:
            _logger.exception("Failed to determine allowed welding feasibility values: %s", e)
            safe_choice = False

        # Apply safe_choice to created z_cad_import_processing records if applicable
        if safe_choice:
            for zrec in created_records:
                if 'z_welding_feasibility_status' in zrec._fields:
                    try:
                        zrec.write({'z_welding_feasibility_status': safe_choice})
                    except Exception:
                        _logger.exception("Could not write welding status to z_cad_import_processing %s", zrec.id)

        # Call CAD import with context as original code
        try:
            ctx_records = created_records.with_context(default_z_welding_feasibility_status=safe_choice) if safe_choice else created_records
            _logger.info("Calling create_product_from_cad_import for zcad ids: %s", created_records.ids)
            res = ctx_records.create_product_from_cad_import()
            # IGNORE any action returned by that method (dict with 'type') to prevent redirect/opening new pages
            if isinstance(res, dict) and res.get('type'):
                _logger.info("Ignored action returned by create_product_from_cad_import(): %s", res.get('type'))
            # If it returns a list/tuple/other, we ignore it as well
        except Exception as e:
            _logger.exception("Error running create_product_from_cad_import: %s", e)
            raise UserError(_("Product creation failed: %s") % (e,))

        # AFTER product creation: try to match created z_cad_import_processing -> created product and link to original items
        # We'll match by z_odoo_default_code (default_code) or z_object
        for item_id, zcad_id in item_to_zcad.items():
            if not zcad_id:
                continue  # either already linked or failed earlier
            try:
                item = ItemModel.browse(item_id)
                zcad = ZCad.browse(zcad_id)
                # try common linking fields: if zcad has product_id or product_tmpl_id, use them
                linked_prod = False
                if getattr(zcad, 'z_product_id', False):
                    linked_prod = zcad.z_product_id
                # Alternatively many implementations create a product.template with default_code == z_odoo_default_code
                if not linked_prod:
                    linked_prod = ProductProduct.search([
                        '|',
                            ('default_code', '=', zcad.z_odoo_default_code),
                        '|',
                            ('default_code', '=', zcad.z_drawing_number),
                            ('name', 'ilike', zcad.z_description)
                    ], limit=1)
                if linked_prod:
                    try:
                        item.write({'z_product_id': linked_prod.id})
                    except Exception:
                        _logger.exception("Failed to write created product to item %s", item.id)
            except Exception:
                _logger.exception("Failed to link created product for item_id=%s, zcad_id=%s", item_id, zcad_id)

        # Archive created_records as before
        try:
            created_records.write({'z_active': False})
        except Exception:
            _logger.exception("Could not archive created z_cad_import_processing records.")

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Products created'),
                'message': _('Products were created for unmatched items and linked.'),
                'type': 'success',
                'sticky': False,
            },
            'context': {'no_redirect': True, 'no_action': True, 'reload': False}
        }

    def _gather_component_and_step_lines(self):
        # Return tuple (component_lines, step_lines) suitable for mrp_helpers.create_bom_from_capture.
        # component_lines: [{'z_product_id': product.id, 'product_qty': qty}, ...]
        # step_lines: [{'name': str, 'workcenter_id': id|False, 'duration': float, 'is_fixed': bool}, ...]

        component_lines = []
        step_lines = []

        # gather components from capture items
        for item in self.z_capture_product_items:
            # try to resolve product
            product = getattr(item, 'z_product_id', False) or getattr(item, 'product_id', False)
            qty = getattr(item, 'z_quantity', None) or getattr(item, 'quantity', None) or 1.0
            try:
                qty = float(qty or 1.0)
            except Exception:
                qty = 1.0
            if product and product.exists():
                component_lines.append({
                    'z_product_id': product.id,
                    'product_qty': qty,
                })
            else:
                # skip items without product
                _logger.warning("Capture %s item %s has no mapped product; skipping in BOM creation.",
                                self.id, getattr(item, 'id', '?'))

        # gather steps
        for step in self.z_manufacture_step_ids:
            step_lines.append({
                'name': step.name or f"Step {step.sequence or ''}",
                'workcenter_id': step.workcenter_id.id if getattr(step, 'workcenter_id', False) else False,
                'duration': float(getattr(step, 'duration', 0.0) or 0.0),
                'is_fixed': bool(getattr(step, 'is_fixed', False)),
            })

        return component_lines, step_lines

    def action_create_mo(self):
        # Create MO(s) for this capture.product (or for recordset).
        # Returns action to open created production(s) if any.
        
        self.ensure_one()
        helper = self.env['capture.manufacture.helpers']
        created = []
        errors = []

        try:
            prod = helper.create_mo_from_capture(self)
            created.append(prod.id)
        except Exception as e:
            # bubble up a clear UserError
            raise UserError(_("Failed to create MO for capture %s: %s") % (self.display_name or self.id, e))

        # If created one: open form
        if len(created) == 1:
            action = {
                'type': 'ir.actions.act_window',
                'res_model': 'mrp.production',
                'view_mode': 'form',
                'res_id': created[0],
                'target': 'current',
            }
            return action

        # multiple: show tree
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'mrp.production',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', created)],
            'target': 'current',
        }

    @api.depends('z_capture_product_items.z_quantity', 'z_capture_product_items')
    def _compute_items_info(self):
        for rec in self:
            items = rec.z_capture_product_items
            rec.z_items_count = len(items)
            total = 0.0
            for it in items:
                try:
                    total += float(getattr(it, 'z_quantity', 0.0) or 0.0)
                except Exception:
                    total += 0.0
            rec.z_total_quantity = total

    def action_open_capture_items(self):
        self.ensure_one()
        action = {
            'name': _('Positions for %s') % (self.display_name or self.z_name),
            'type': 'ir.actions.act_window',
            'res_model': 'capture.product.items',
            'view_mode': 'tree,form',
            'domain': [('z_capture_product_id', '=', self.id)],
            'context': {'default_z_capture_product_id': self.id},
            'target': 'current',
        }
        return action

    @api.depends('z_attachment_id', 'z_attachment_datas', 'z_attachment_filename')
    def _compute_attachment_status(self):
        for record in self:
            if record.z_attachment_id:
                record.z_anhang_status = _('Attached (File): %s') % (record.z_attachment_id.name)
            elif record.z_attachment_datas and record.z_attachment_filename:
                record.z_anhang_status = _('Attached (Direct): %s') % (record.z_attachment_filename)
            elif record.z_attachment_datas:
                record.z_anhang_status = _('Attached (Direct): No filename')
            else:
                record.z_anhang_status = _('No file attached')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('z_name', 'New') == 'New':
                vals['z_name'] = self.env['ir.sequence'].next_by_code('capture.product') or 'New'
        records = super(CaptureProduct, self).create(vals_list)

        for record in records:
            if record.z_attachment_id:
                record.z_attachment_id.write({
                    'res_model': 'capture.product',
                    'res_id': record.id,
                })
                _logger.info(f"VALS: {record.z_name}")
        return records

    def write(self, vals):
        result = super(CaptureProduct, self).write(vals)
        # Link attachment to this record if one was uploaded
        if 'z_attachment_id' in vals and vals['z_attachment_id']:
            attachment = self.env['ir.attachment'].browse(vals['z_attachment_id'])
            attachment.write({
                'res_model': 'capture.product',
                'res_id': self.id,
            })
        return result
    
    def action_done(self):
        # Set status to done
        self.z_state = 'done'

    def action_cancel(self):
        # Set status to cancel
        self.z_state = 'cancel'

    def action_show_comment_form(self):
        # Open comment form view
        return {
            'type': 'ir.actions.act_window',
            'z_name': 'Kommentar',
            'res_model': 'capture.product',
            'res_id': self.id,
            'view_mode': 'form',
            'view_id': self.env.ref('capture_sale_products.capture_product_comment_form_view').id,
            'target': 'current',
        }

    def action_submit_and_fetch_parseur(self):
        self.ensure_one()

        if self.z_task_id:
            raise UserError(_("This attachment has already been processed by Project Task. No further processing is required."))

        if self.z_state not in ('new',):
            raise UserError(_("Dokument bereits beauftragt oder verarbeitet. Status: %s") % 
                            dict(self._fields['z_state'].selection).get(self.z_state))

        if self.z_attachment_id:
            attachment_data = base64.b64decode(self.z_attachment_id.datas)
            filename = self.z_attachment_id.name
            mimetype = self.z_attachment_id.mimetype
        elif self.z_attachment_datas:
            attachment_data = base64.b64decode(self.z_attachment_datas)
            filename = self.z_attachment_filename or 'uploaded_file.pdf'
            mimetype = 'application/pdf'
        else:
            raise UserError(_("No attachment found to submit."))

        params = {
            'capture_product_id': self.id,
            'capture_product_name': self.z_name,
            'partner_name': self.z_partner_id.name if self.z_partner_id else '',
        }

        client = NetworkClient()

        document_id = client.upload_document_to_parseur(attachment_data, filename, mimetype, params)
        self.z_parseur_document_id = document_id
        self.z_state = 'in_progress'

        result_data = client.poll_parseur_document(document_id)

        self.z_drawing_number = self._clean_text(
            result_data.get('Zeichnungsnummer')
            or result_data.get('drawing_number')
            or result_data.get('DokumentNr')
            or result_data.get('Dokument_Nr')
            or result_data.get('Dokument-Nr')
            or ''
        )

        positionen = (
            result_data.get('Positionen') or
            result_data.get('positions') or
            result_data.get('items') or
            result_data.get('line_items')
        )

        if not positionen:
            raise UserError(_("No Positionen/Items found in parsed result."))

        created, updated, deleted = self._sync_positionen_data(self, positionen)

        if created or updated:
            self.z_state = 'done'
            _logger.info(
                "Sync result for capture %s: created=%s, updated=%s, deleted=%s",
                self.id, created, updated, deleted
            )
        else:
            raise UserError(_("Parsed data received but no items were created or updated."))

        self.z_parseur_response_data = json.dumps(result_data, indent=2, ensure_ascii=False)

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Success'),
                'message': _('Document uploaded and parsed successfully.'),
                'type': 'success',
                'sticky': False,
            }
        }

    def _parse_quantity(self, quantity_str):
        # Parse quantity string to float, handling various formats
        if not quantity_str:
            return 0.0

        # Clean the string - remove spaces and common units
        cleaned = str(quantity_str).strip()

        # Remove common units (case insensitive)
        units_to_remove = ['stk', 'stück', 'pieces', 'pcs', 'pc', 'kg', 'g', 'l', 'ml', 'm', 'cm', 'mm']
        for unit in units_to_remove:
            cleaned = re.sub(r'\s*' + re.escape(unit) + r'\s*$', '', cleaned, flags=re.IGNORECASE)

        # Handle different European number formats
        # Check if it's a European format with thousands separator
        if ',' in cleaned and '.' in cleaned:
            # Could be either 1,000.50 (US) or 1.000,50 (European)
            # Determine by position of comma and dot
            comma_pos = cleaned.rfind(',')
            dot_pos = cleaned.rfind('.')

            if comma_pos > dot_pos:
                # European format: 1.000,50 -> remove dots, replace comma with dot
                cleaned = cleaned.replace('.', '').replace(',', '.')
            else:
                # US format: 1,000.50 -> remove commas
                cleaned = cleaned.replace(',', '')
        elif ',' in cleaned:
            # Only comma - could be thousands separator or decimal
            # If exactly 2 digits after comma, it's likely decimal
            # If 3+ digits after comma, it's likely thousands separator
            comma_pos = cleaned.rfind(',')
            after_comma = cleaned[comma_pos + 1:]

            if len(after_comma) == 2 and after_comma.isdigit():
                # Likely decimal separator (e.g., 1,00 or 24,50)
                cleaned = cleaned.replace(',', '.')
            elif len(after_comma) == 3 and after_comma.isdigit():
                # Could be thousands separator (e.g., 1,000) or decimal (e.g., 1,500)
                # Check if there are more digits before comma
                before_comma = cleaned[:comma_pos]
                if len(before_comma) <= 3 and before_comma.isdigit():
                    # Likely decimal separator
                    cleaned = cleaned.replace(',', '.')
                else:
                    # Likely thousands separator
                    cleaned = cleaned.replace(',', '')
            else:
                # Default to decimal separator for other cases
                cleaned = cleaned.replace(',', '.')

        # Extract numeric part using regex - handle both integer and decimal numbers
        match = re.search(r'(\d+(?:[.,]\d+)?)', cleaned)
        if match:
            numeric_str = match.group(1)
            # If we still have a comma, it's a decimal separator
            if ',' in numeric_str:
                numeric_str = numeric_str.replace(',', '.')

            try:
                result = float(numeric_str)
                _logger.info(f"Successfully parsed quantity '{quantity_str}' -> {result}")
                return result
            except ValueError:
                _logger.warning(f"Failed to convert to float: {numeric_str} from {quantity_str}")
                return 0.0

        _logger.warning(f"No numeric value found in quantity: {quantity_str}")
        return 0.0

    def _parse_date(self, date_str):
        # Parse date string to date object, handling various formats
        if not date_str:
            return False

        # Clean the string
        cleaned = str(date_str).strip()

        # Common date formats to try
        date_formats = [
            '%Y-%m-%d',  # 2024-01-15
            '%d.%m.%Y',  # 15.01.2024
            '%d/%m/%Y',  # 15/01/2024
            '%d-%m-%Y',  # 15-01-2024
            '%Y/%m/%d',  # 2024/01/15
            '%d.%m.%y',  # 15.01.24
            '%d/%m/%y',  # 15/01/24
            '%d,%m,%Y',  # 15,01,2024
        ]

        for fmt in date_formats:
            try:
                parsed_date = datetime.strptime(cleaned, fmt).date()
                return parsed_date
            except ValueError:
                continue

        _logger.warning(f"Failed to parse date: {date_str}")
        return False

    def _clean_text(self, text):
        # Clean text field, removing extra whitespace and handling None values
        if not text:
            return ''
        return str(text).strip()

    def _normalize_pos_value(self, raw_pos, default_index):
        if raw_pos is not None and raw_pos != '':
            try:
                return int(float(raw_pos))
            except Exception:
                pass

        return default_index

    # def action_fill_target_products_for_bom(self):
    #     self.ensure_one()

    #     items = self.z_capture_product_items
    #     if not items:
    #         return

    #     Product = self.env['product.product']
    #     target_product = False

    #     if self.z_drawing_number:
    #         target_product = Product.search([
    #             ('default_code', '=', self.z_drawing_number)
    #         ], limit=1)

    #     if not target_product:
    #         for item in items:
    #             if item.z_product_id:
    #                 target_product = item.z_product_id
    #                 break

    #             if item.z_drawing_number:
    #                 target_product = Product.search([
    #                     ('default_code', '=', item.z_drawing_number)
    #                 ], limit=1)
    #                 if target_product:
    #                     break

    #     if not target_product:
    #         return {
    #             'type': 'ir.actions.client',
    #             'tag': 'display_notification',
    #             'params': {
    #                 'title': _('Zielprodukt für Stückliste füllen'),
    #                 'message': _(
    #                     'Kein bestehendes Produkt gefunden. '
    #                     'Bitte zuerst Produkte anlegen oder zuordnen.'
    #                 ),
    #                 'type': 'warning',
    #                 'sticky': False,
    #             }
    #         }

    #     items.write({'z_target_product_id': target_product.id})

    #     self.z_state = 'target_created'

    #     return {
    #         'type': 'ir.actions.client',
    #         'tag': 'display_notification',
    #         'params': {
    #             'title': _('Zielprodukt gesetzt'),
    #             'message': _('Bestehendes Produkt wurde als Zielprodukt gesetzt.'),
    #             'type': 'success',
    #             'sticky': False,
    #         }
    #     }

    def action_create_bills_of_materials(self):
        self.ensure_one()

        if self.z_attachment_type != 'bom':
            raise UserError(
                _("Bill of Materials can only be created for BOM attachments.")
            )

        if not self.z_target_product:
            raise UserError(
                _("Please set the target product (Zielprodukt) before creating the BOM.")
            )

        items = self.z_capture_product_items
        if not items:
            raise UserError(_("No items found."))

        missing = items.filtered(lambda i: not i.z_product_id)
        if missing:
            names = ", ".join(missing.mapped('name'))
            raise UserError(_(
                "The following items have no linked product:\n%s"
            ) % names)

        MrpBom = self.env['mrp.bom']
        MrpBomLine = self.env['mrp.bom.line']

        target_product = self.z_target_product

        bom = MrpBom.search([
            ('product_id', '=', target_product.id)
        ], limit=1)

        if not bom:
            bom = MrpBom.create({
                'product_tmpl_id': target_product.product_tmpl_id.id,
                'product_id': target_product.id,
            })

        for item in items:
            line = bom.bom_line_ids.filtered(
                lambda l: l.product_id.id == item.z_product_id.id
            )
            if line:
                line.product_qty += item.z_quantity or 1.0
            else:
                MrpBomLine.create({
                    'bom_id': bom.id,
                    'product_id': item.z_product_id.id,
                    'product_qty': item.z_quantity or 1.0,
                })

            item.z_mrp_bom_id = bom.id

        self.z_bom_id = bom.id
        self.z_state = 'target_created'

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('BOM created'),
                'message': _('Bill of Material was created successfully.'),
                'type': 'success',
                'sticky': False,
            }
        }

    # def action_create_bills_of_materials(self):
    #     # Create / update BOMs from this capture.product's items.
    #     # - Groups items by target product (z_target_product_id) and commission tag.
    #     # - For each group, either finds existing BOM (for target product) or reuses it,
    #     # only creates a new BOM if none exists.
    #     # - Links z_mrp_bom_id / z_mrp_bom_line_id on the items.
        
    #     self.ensure_one()
    #     Item = self.env['capture.product.items']
    #     MrpBom = self.env['mrp.bom']
    #     MrpBomLine = self.env['mrp.bom.line']

    #     items = self.z_capture_product_items.filtered(lambda i: i.z_target_product_id)
    #     if not items:
    #         raise UserError(_("Keine Zielprodukte in den Positionen gefunden. "
    #                         "Bitte zuerst 'Zielproduckt für Stückliste füllen' ausführen."))

    #     missing_product = items.filtered(lambda i: not i.z_product_id)
    #     if missing_product:
    #         names = ", ".join(missing_product.mapped(lambda r: r.name or str(r.z_position)))
    #         raise UserError(
    #             _("Für folgende Positionen ist kein Produkt verknüpft: %s. "
    #             "Bitte zuerst Produkte zuordnen.") % names
    #         )

    #     groups_by_target = {}
    #     for it in items:
    #         tgt = it.z_target_product_id.id
    #         if not tgt:
    #             continue
    #         groups_by_target.setdefault(tgt, []).append(it)

    #     created_or_updated = 0
    #     processed_items = []

    #     for tgt_id, group_items in groups_by_target.items():
    #         target_product = self.env['product.product'].browse(tgt_id)
    #         if not target_product:
    #             continue

    #         existing_boms = MrpBom.search([('product_id', '=', target_product.id)])
    #         bom = False
    #         if existing_boms:
    #             bom = existing_boms[0]
    #             if len(existing_boms) > 1:
    #                 _logger.warning(
    #                     "Multiple BOMs found for product %s (ids=%s). Using the first one: %s",
    #                     target_product.display_name, existing_boms.ids, bom.id
    #                 )
    #         if not bom:
    #             bom = MrpBom.create({
    #                 'product_tmpl_id': target_product.product_tmpl_id.id,
    #                 'product_id': target_product.id,
    #             })

    #         grouped = {}
    #         for it in group_items:
    #             prod_id = it.z_product_id.id if it.z_product_id else False

    #             com_tag = ''
    #             if hasattr(it, 'z_com_tag') and it.z_com_tag:
    #                 com_tag = str(it.z_com_tag).strip()
    #             elif hasattr(it, 'z_mrp_bom_line_com_tag') and getattr(it, 'z_mrp_bom_line_com_tag', False):
    #                 com_tag = str(it.z_mrp_bom_line_com_tag or '').strip()

    #             key = (prod_id, com_tag or '')
    #             grouped.setdefault(key, []).append(it)

    #         for (prod_id, com_tag), items_in_grp in grouped.items():
    #             total_qty = sum((it.z_quantity or 0.0) for it in items_in_grp)

    #             match_line = bom.bom_line_ids.filtered(
    #                 lambda l: l.product_id.id == prod_id and
    #                         (getattr(l, 'x_commission_tag', False) or '') == (com_tag or '')
    #             )
    #             if match_line:
    #                 bline = match_line[0]
    #                 if bline.product_qty != total_qty:
    #                     bline.product_qty = total_qty
    #             else:
    #                 bline = MrpBomLine.create({
    #                     'bom_id': bom.id,
    #                     'product_id': prod_id,
    #                     'product_qty': total_qty,
    #                     'x_commission_tag': com_tag if com_tag else False,
    #                 })

    #             for it in items_in_grp:
    #                 it.z_mrp_bom_id = bom.id
    #                 it.z_mrp_bom_line_id = bline.id
    #                 processed_items.append(it.id)

    #             created_or_updated += 1

    #         for it in self.z_capture_product_items.filtered(
    #                 lambda r: r.z_product_id and r.z_product_id.id == target_product.id):
    #             it.z_mrp_bom_id = bom.id

    #     return {
    #         'type': 'ir.actions.client',
    #         'tag': 'display_notification',
    #         'params': {
    #             'title': _('Stücklisten erstellt'),
    #             'message': _('%s BOM line(s) created/updated and %s item(s) linked.') % 
    #                     (created_or_updated, len(processed_items)),
    #             'type': 'success' if created_or_updated else 'warning',
    #             'sticky': False,
    #         }
    #     }

    def action_create_sale_order(self):
        self.ensure_one()

        if not self.z_partner_id:
            raise UserError(_('Choose Client!'))
        if not self.z_capture_product_items:
            raise UserError(_('Add product!'))

        SaleOrder = self.env['sale.order']

        ProductProduct = self.env['product.product']
        ProductTemplate = self.env['product.template']

        # Create Sale Order
        sale_order_vals = {
            'partner_id': self.z_partner_id.id,
            'company_id': self.z_company_id.id,
            'origin': self.z_name,
        }

        if 'x_studio_anfragebestelldatum' in SaleOrder._fields:
            sale_order_vals['x_studio_anfragebestelldatum'] = self.create_date

        if 'x_studio_betreffend' in SaleOrder._fields:
            sale_order_vals['x_studio_betreffend'] = self.z_name

        sale_order = self.env['sale.order'].create(sale_order_vals)

        default_categ = self.env.ref('product.product_category_all', raise_if_not_found=False) \
                        or self.env['product.category'].search([], limit=1)
        if not default_categ:
            default_categ = self.env['product.category'].create({'z_name': _('Capture Products')})

        for item in self.z_capture_product_items:
            product = False

            if item.z_product_id:
                product = item.z_product_id
                if item.z_index:
                    product.write({'x_studio_indexnummer': item.z_index})
                if not product.product_tmpl_id.categ_id:
                    product.product_tmpl_id.write({'categ_id': default_categ.id})
            else:
                # First, try to find a product by customer_article_number
                if item.z_customer_article_number:
                    ProductProduct = self.env['product.product']
                    if (
                        item.z_customer_article_number
                        and 'x_studio_ihre_artikelnummer' in ProductProduct._fields
                    ):
                        product = ProductProduct.search([
                            ('x_studio_ihre_artikelnummer', '=', item.z_customer_article_number)
                        ], limit=1)
                    else:
                        product = False

                if product:
                    # If found, link product to the item
                    item.z_product_id = product
                    if item.z_index:
                        product.write({'x_studio_indexnummer': item.z_index})

                else:
                    categ_id = item.z_product_categ_id.id if item.z_product_categ_id else default_categ.id
                    template_vals = {
                        'name': item.name or 'Unnamed',
                        'sale_ok': True,
                        'purchase_ok': True,
                        'type': 'consu',
                        'invoice_policy': 'order',
                        'categ_id': categ_id,
                        'description': item.z_description or "",
                    }
                    if 'x_studio_zeichnungsnummer' in ProductTemplate._fields:
                        template_vals['x_studio_zeichnungsnummer'] = item.z_drawing_number

                    if 'x_studio_indexnummer' in ProductTemplate._fields:
                        template_vals['x_studio_indexnummer'] = item.z_index

                    if 'x_studio_ihre_artikelnummer' in ProductTemplate._fields:
                        template_vals['x_studio_ihre_artikelnummer'] = item.z_customer_article_number

                    product_template = ProductTemplate.create(template_vals)
                    product = product_template.product_variant_id
                    item.z_product_id = product
                    if 'x_studio_indexnummer' in ProductTemplate._fields:
                        item.z_product_index = product_template.x_studio_indexnummer

            line_vals = {
                'order_id': sale_order.id,
                'product_id': product.id,
                'product_uom_qty': item.z_quantity or 1.0,
                'price_unit': getattr(product, 'lst_price', 0.0),
                'tax_id': [(6, 0, [self._get_default_tax().id])] if self._get_default_tax() else False,
            }

            if 'x_studio_liefertermin' in self.env['sale.order.line']._fields and item.z_delivery_date:
                line_vals['x_studio_liefertermin'] = item.z_delivery_date

            self.env['sale.order.line'].create(line_vals)

        company_email = self.env.company.email or 'info@aerni.com'
        sale_order.message_post(
            body=_("Dieser Verkaufsauftrag wurde aus der Produkterfassung erstellt. "
                "ID der Erfassung: %s") % self.id,
            email_from=company_email,
            message_type='comment',
            subtype_xmlid='mail.mt_comment'
        )

        # Status update 
        self.z_state = 'target_created'

        return {
            'name': _('Sale Order'),
            'type': 'ir.actions.act_window',
            'res_model': 'sale.order',
            'view_mode': 'form',
            'res_id': sale_order.id,
        }

    def _find_or_create_product_in_company(self, item, company, env):
        # Find or create product in the specified company

        # 1. Search by customer article number
        product = False
        if item.z_customer_article_number:
            product = env['product.product'].search([
                ('default_code', '=', item.z_customer_article_number),
                '|', ('company_id', '=', company.id), ('company_id', '=', False)
            ], limit=1)

        # 2. Search by drawing number
        if not product and item.z_drawing_number:
            product = env['product.product'].search([
                ('default_code', '=', item.z_drawing_number),
                '|', ('company_id', '=', company.id), ('company_id', '=', False)
            ], limit=1)

        # 3. Search by name
        if not product and item.name:
            product = env['product.product'].search([
                ('name', 'ilike', item.name),
                '|', ('company_id', '=', company.id), ('company_id', '=', False)
            ], limit=1)

        # 4. Create a new product if none found
        if not product:
            # Get default category (category has no company_id)
            default_category = env['product.category'].search([
                ('name', '=', 'All')
            ], limit=1)

            if not default_category:
                # If category 'All' is not found, take the first available category
                default_category = env['product.category'].search([], limit=1)

            if not default_category:
                # If no categories exist, create a default one
                default_category = env['product.category'].create({
                    'z_name': 'Capture Products',
                    'parent_id': False,
                })

            # Create the new product
            product_vals = {
                'name': item.name or _('Unnamed Product'),
                'type': 'product',
                'sale_ok': True,
                'purchase_ok': True,
                'default_code': item.z_customer_article_number or item.z_drawing_number,
                'list_price': 0.0,
                'company_id': False,
                'categ_id': default_category.id,
            }

            # Add Description
            if item.z_description:
                product_vals['description'] = item.z_description

            product = env['product.product'].create(product_vals)
            _logger.info(f'New product created: {product.name} (ID: {product.id}) in company {company.name}')

        return product

    def _get_default_tax(self):
        tax_81 = self.env['account.tax'].browse(81)
        _logger.warning(f"🧾 TAX DEBUG: tax_81={tax_81.name if tax_81.exists() else 'NOT FOUND'} (id=81)")
        if tax_81 and tax_81.exists():
            return tax_81
        return False

    def _extract_raw_pos(self, position_data, idx):
        for fname in ['Pos', 'Position', 'position', 'ETPos', 'EtPos', 'z_position', 'pos']:
            if fname in position_data:
                val = position_data[fname]
                if val is None or val == '':
                    return None
                return val
        return None

    def _sync_positionen_data(self, rec, positionen_array):
        if not positionen_array:
            return (0, 0, 0)

        ItemModel = self.env['capture.product.items']

        try:
            rec.z_capture_product_items.unlink()
        except Exception as e:
            _logger.error("Failed to unlink old capture items for rec %s: %s", rec.id, e)

        created = 0
        updated = 0
        deleted = 0  

        for idx, position_data in enumerate(positionen_array):
            if not isinstance(position_data, dict):
                continue

            raw_pos = rec._extract_raw_pos(position_data, idx)
            pos_int = rec._normalize_pos_value(raw_pos, idx + 1)

            article = rec._clean_text(
                position_data.get('Artikel')
                or position_data.get('Artikel-Nr')
                or position_data.get('Artikel_Nr')
                or position_data.get('ArtikelNr')
                or position_data.get('KundenArtikelnummer')
                or position_data.get('customer_article')
                or position_data.get('article')
                or ''
            )
            name = rec._clean_text(
                position_data.get('Name')
                or position_data.get('name')
                or position_data.get('Bezeichnung')
                or position_data.get('Benennung1')
                or position_data.get('Benennung_1')
                or position_data.get('Benennung 1')
                or ''
            )
            z_description = rec._clean_text(
                position_data.get('Beschreibung')
                or position_data.get('description')
                or position_data.get('Benennung2')
                or position_data.get('Benennung_2')
                or position_data.get('Benennung 2')
                or position_data.get('Bemerkung')
                or ''
            )
            drawing_number = rec._clean_text(
                position_data.get('Zeichnungsnummer')
                or position_data.get('drawing_number')
                or position_data.get('z_drawing_number')
                or position_data.get('DokumentNr')
                or position_data.get('Dokument_Nr')
                or position_data.get('Dokument-Nr')
                or position_data.get('Dokumente')
                or ''
            )
            z_index = rec._clean_text(
                position_data.get('Index')
                or position_data.get('Rev')
                or position_data.get('REV')
                or position_data.get('Version')
                or position_data.get('version')
                or position_data.get('Revision')
                or position_data.get('revision')
                or ''
            )
            z_material_certificate = rec._clean_text(
                position_data.get('materialzeugnis')
                or position_data.get('material_certificate')
                or ''
            )
            qty_raw = (
                position_data.get('MengeME')
                or position_data.get('Menge')
                or position_data.get('menge')
                or position_data.get('quantity')
                or position_data.get('qty')
                or 0
            )
            delivery_raw = (
                position_data.get('LieferterminGewünscht')
                or position_data.get('Liefertermin')
                or position_data.get('lieferdatum')
                or position_data.get('delivery_date')
                or position_data.get('z_delivery_date')
                or ''
            )

            item_vals = {
                'z_capture_product_id': rec.id,
                'z_position': pos_int,
                'name': name or f"Position {pos_int}",
                'z_description': z_description,
                'z_drawing_number': drawing_number,
                'z_index': z_index,
                'z_material_certificate': z_material_certificate,
                'z_customer_article_number': article,
                'z_quantity': rec._parse_quantity(qty_raw),
                'z_delivery_date': (rec._parse_date(delivery_raw) or False),
            }

            try:
                ItemModel.create(item_vals)
                created += 1
            except Exception as e:
                _logger.error("Failed to create item at idx=%s (pos=%s): %s", idx, pos_int, e)

        _logger.info("FULL REBUILD for capture_product %s: created=%s, updated=%s, deleted=%s",
                    rec.id, created, updated, deleted)
        return (created, updated, deleted)

    def action_process_again(self):
        client = NetworkClient()
        for rec in self:
            if not rec.z_parseur_document_id:
                raise UserError(_("Kein Parseur-Dokument gefunden."))

            # UI holat
            rec.z_state = "in_progress"

            _logger.info("Retrying Parseur document %s from Odoo button...", rec.z_parseur_document_id)
            try:
                client.retry_document(rec.z_parseur_document_id)
            except Exception as e:
                _logger.error("Error calling retry_document(%s): %s", rec.z_parseur_document_id, e)
                raise UserError(_("Parseur Reprocess fehlgeschlagen: %s") % e)

            parsed_result = client.poll_parseur_document(rec.z_parseur_document_id)

            if not isinstance(parsed_result, dict):
                # safety
                try:
                    parsed_result = json.loads(parsed_result or "{}")
                except Exception as e:
                    raise UserError(_("Konnte Parseur-Ergebnis nicht als JSON lesen: %s") % e)

            positionen = (
                parsed_result.get('Positionen')
                or parsed_result.get('positions')
                or parsed_result.get('items')
                or parsed_result.get('line_items')
            )

            if not positionen:
                raise UserError(_("Keine Positionen/Items im Parseur-Ergebnis gefunden."))

            created, updated, deleted = rec._sync_positionen_data(rec, positionen)

            rec.z_parseur_response_data = json.dumps(parsed_result, indent=2, ensure_ascii=False)

            rec.z_state = "done"

            company_email = self.env.company.email or 'info@aerni.com'
            rec.message_post(
                body=_("Parseur document re-processed. Created: %s, Updated: %s, Deleted: %s") % 
                    (created, updated, deleted),
                email_from=company_email,
                message_type='comment',
                subtype_xmlid='mail.mt_comment'
            )

        _logger.info("Reprocessing & FULL REBUILD finished successfully.")
        return True
