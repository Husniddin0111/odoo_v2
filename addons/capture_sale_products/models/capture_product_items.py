# -*- coding: utf-8 -*-

import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

class CaptureProductItems(models.Model):
    _name = 'capture.product.items'
    _description = 'Produkterfassung Verkauf Positionen'
    _order = 'id'

    z_position = fields.Integer(
        string='Position',
        required=True,
        default=0,
        index=True)
    name = fields.Char('Name', required=True)
    z_description = fields.Text('Beschreibung')
    z_drawing_number = fields.Char('Zeichnungsnummer')
    z_index = fields.Char('Index')
    z_material_certificate = fields.Char('Materialzeugnis')
    z_customer_article_number = fields.Char('Kundenartikelnummer')
    z_quantity = fields.Float('Menge', default=0.0)
    z_delivery_date = fields.Date('Liefertermin')

    z_capture_product_id = fields.Many2one(
        'capture.product',
        string='Produkterfassung Verkauf',
        required=True,
        ondelete='cascade'
    )

    z_product_index = fields.Char(
        string='Produkt-Index'
    )

    z_product_categ_id = fields.Many2one(
        'product.category',
        string='Produktkategorie',
        required=False,
    )

    z_sale_line_id = fields.Many2one('sale.order.line', string="Sale Order Line")

    z_product_id = fields.Many2one(
        'product.product',
        string='Linked Product',
        help='Product created or found for this item'
    )
    
    # z_target_product_id = fields.Many2one(
    #     'product.product',
    #     string='Zielprodukt (Target product)',
    #     help='Target product used when building BOM from grouped items'
    # )

    z_notes = fields.Text('Notes', help='Additional z_notes for this item')
    
    # --- BOM linking fields ---
    z_mrp_bom_id = fields.Many2one(
        'mrp.bom',
        string='BOM',
        ondelete='set null',
        help='BOM created/linked when building Stückliste'
    )

    z_mrp_bom_line_id = fields.Many2one(
        'mrp.bom.line',
        string='BOM Line',
        ondelete='set null',
        help='BOM line created/linked for this item'
    )

    z_mrp_bom_line_com_tag = fields.Char(
        string='Commission Tag',
        help='Commission/Comment tag used for grouping BOM lines'
    )
    
    z_supplier_article_number = fields.Char(string="Supplier Article Number")
    z_supplier_catalogue_price = fields.Float(string="Supplier Catalogue Price")
    z_discount_level = fields.Float(string="Discount Level (%)")
    z_discount_project = fields.Float(string="Discount Project (%)")
    z_price_per_unit = fields.Float(string="Price per Unit")
    z_subtotal = fields.Float(string="Subtotal", compute="_compute_z_subtotal", store=True)
    z_is_extra = fields.Boolean(string="Is Extra", default=False)

    @api.depends('z_quantity', 'z_price_per_unit', 'z_discount_level', 'z_discount_project')
    def _compute_z_subtotal(self):
        for line in self:
            base = (line.z_quantity or 0.0) * (line.z_price_per_unit or 0.0)
            discount_1 = base * ((line.z_discount_level or 0.0) / 100)
            discount_2 = (base - discount_1) * ((line.z_discount_project or 0.0) / 100)
            line.z_subtotal = base - discount_1 - discount_2

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if 'z_position' not in vals or vals['z_position'] is None:
                capture_product_id = vals.get('z_capture_product_id')
                if capture_product_id:
                    last = self.search(
                        [('z_capture_product_id', '=', capture_product_id)],
                        order='z_position desc',
                        limit=1,
                    )
                    vals['z_position'] = (last.z_position + 1) if last else 1

        records = super(CaptureProductItems, self).create(vals_list)

        for record in records:
            try:
                if not record.z_product_id:
                    record._auto_match_product()
            except Exception as e:
                _logger.exception(f"Auto-match after create failed for item {record.id}: {e}")

        return record

    @api.onchange('z_customer_article_number', 'z_drawing_number', 'z_index')
    def _onchange_ident_fields_unlink_and_match(self):
        # When key identification fields change in the UI:
        # - unlink existing product and BOM links
        # - try to auto-match again based on new values
        
        for rec in self:
            if not rec._origin:
                try:
                    rec._auto_match_product()
                except Exception as e:
                    _logger.exception(
                        "Auto-match on onchange (new line) failed for line (pos %s): %s",
                        rec.z_position, e
                    )
                continue

            # old values
            old_cust = rec._origin.z_customer_article_number
            old_draw = rec._origin.z_drawing_number
            old_index = rec._origin.z_index

            # new values
            new_cust = rec.z_customer_article_number
            new_draw = rec.z_drawing_number
            new_index = rec.z_index

            customer_changed = old_cust != new_cust
            drawing_changed = old_draw != new_draw
            index_changed = old_index != new_index

            if not (customer_changed or drawing_changed or index_changed):
                continue

            rec.z_product_id = False

            # if hasattr(rec, 'z_target_product_id'):
            #     rec.z_target_product_id = False
            if hasattr(rec, 'z_mrp_bom_id'):
                rec.z_mrp_bom_id = False
            if hasattr(rec, 'z_mrp_bom_line_id'):
                rec.z_mrp_bom_line_id = False

            try:
                rec._auto_match_product()
            except Exception as e:
                _logger.exception(
                    "Auto-match on onchange (changed ident fields) failed for line (pos %s): %s",
                    rec.z_position, e
                )

    # ==== Auto Match Helper ====
    def _auto_match_product(self):
        self.ensure_one()
        candidate = None

        cust_art = (self.z_customer_article_number or '').strip()
        draw = (self.z_drawing_number or '').strip()

        # determine company context if available
        company_id = False
        try:
            company_id = self.z_capture_product_id.z_company_id.id if self.z_capture_product_id and self.z_capture_product_id.z_company_id else False
        except Exception:
            company_id = False

        PP = self.env['product.product'].sudo()
        PT = self.env['product.template'].sudo()

        # 1) Variant-level search by default_code (customer article)
        if cust_art:
            candidate = PP.search([
                ('default_code', '=', cust_art),
                '|', ('company_id', '=', False), ('company_id', '=', company_id)
            ], limit=1)
            if not candidate and 'x_studio_ihre_artikelnummer' in PP._fields:
                candidate = PP.search([
                    ('x_studio_ihre_artikelnummer', '=', cust_art),
                    '|', ('company_id', '=', False), ('company_id', '=', company_id)
                ], limit=1)

        # 2) variant-level search by drawing number (default_code)
        if not candidate and draw:
            candidate = PP.search([
                ('default_code', '=', draw),
                '|', ('company_id', '=', False), ('company_id', '=', company_id)
            ], limit=1)

        # 3) template-level search by custom drawing field -> choose a variant
        if not candidate and draw:
            if 'x_studio_zeichnungsnummer' in PT._fields:
                tmpl = PT.search([('x_studio_zeichnungsnummer', '=', draw)], limit=1)
            else:
                tmpl = PT.search([('default_code', '=', draw)], limit=1)
            if tmpl:
                candidate = tmpl.product_variant_id or (tmpl.product_variant_ids and tmpl.product_variant_ids[0])

        # 4) fallback: name ilike on variants
        if not candidate and self.name:
            candidate = PP.search([
                ('name', 'ilike', self.name),
                '|', ('company_id', '=', False), ('company_id', '=', company_id)
            ], limit=1)

        if candidate:
            try:
                self.sudo().write({'z_product_id': candidate.id})
                # copy template index if present
                try:
                    if candidate.product_tmpl_id and hasattr(candidate.product_tmpl_id, 'x_studio_indexnummer'):
                        self.sudo().write({'z_product_index': candidate.product_tmpl_id.x_studio_indexnummer})
                except Exception:
                    pass
                return True
            except Exception:
                _logger.exception("Failed to link candidate product to item %s", self.id)
                return False

        return False
    
    def write(self, vals):
        # Ensure that when identification fields are changed via write(),
        # old product and BOM links are cleared (same logic as onchange).
        # Applies to all records in self, not just the first.
        
        # Save old values before write
        old_values = {
            rec.id: {
                "cust": rec.z_customer_article_number,
                "draw": rec.z_drawing_number,
                "index": rec.z_index,
            }
            for rec in self
        }

        res = super(CaptureProductItems, self).write(vals)

        # After write – check which changed
        for rec in self:

            old_cust = old_values[rec.id]["cust"]
            old_draw = old_values[rec.id]["draw"]
            old_index = old_values[rec.id]["index"]

            new_cust = rec.z_customer_article_number
            new_draw = rec.z_drawing_number
            new_index = rec.z_index

            changed = (
                ('z_customer_article_number' in vals and old_cust != new_cust)
                or ('z_drawing_number' in vals and old_draw != new_draw)
                or ('z_index' in vals and old_index != new_index)
            )

            if changed:
                # unlink product
                rec.z_product_id = False

                # unlink BOM
                # if hasattr(rec, 'z_target_product_id') and rec.z_target_product_id:
                #     rec.z_target_product_id = False
                if hasattr(rec, 'z_mrp_bom_id') and rec.z_mrp_bom_id:
                    rec.z_mrp_bom_id = False
                if hasattr(rec, 'z_mrp_bom_line_id') and rec.z_mrp_bom_line_id:
                    rec.z_mrp_bom_line_id = False

        return res

    def action_create_products(self):
        # 1. Produkt erstellen
        
        ProductTemplate = self.env['product.template'].sudo()

        default_categ_id = None
        try:
            default_categ = self.env.ref('product.product_category_all', raise_if_not_found=False)
            if default_categ:
                default_categ_id = default_categ.id
            else:
                default_categ_id = self.env['product.category'].search([], limit=1).id
        except Exception:
            default_categ_id = self.env['product.category'].search([], limit=1).id

        created_templates = self.env['product.template']
        skipped_linked = 0

        for rec in self:
            if rec.z_product_id:
                skipped_linked += 1
                continue

            if not rec.name:
                raise UserError(_(
                    "Bezeichnung (name) ist erforderlich für die Produkterstellung.\n"
                    "Position: %s, Zeichnungsnummer: %s"
                ) % (rec.z_position or '-', rec.z_drawing_number or '-'))

            domain = [('name', '=', rec.name)]
            if rec.z_drawing_number:
                if 'x_studio_zeichnungsnummer' in ProductTemplate._fields:
                    domain.append(('x_studio_zeichnungsnummer', '=', rec.z_drawing_number))
                else:
                    domain.append(('default_code', '=', rec.z_drawing_number))

            existing_tmpl = ProductTemplate.search(domain, limit=1)

            if existing_tmpl and rec.z_drawing_number:
                raise UserError(_(
                    "Ein Produkt mit dem Namen '%s' und der Zeichnungsnummer '%s' "
                    "existiert bereits (Template-ID: %s)."
                ) % (rec.name, rec.z_drawing_number, existing_tmpl.id))

            categ_id = rec.z_product_categ_id.id if rec.z_product_categ_id else default_categ_id
            if not categ_id:
                raise UserError(_(
                    "Keine gültige Produktkategorie gefunden.\n"
                    "Bitte legen Sie mindestens eine Produktkategorie an oder "
                    "füllen Sie das Feld 'Produktkategorie' in der Position."
                ))

            vals = {
                'name': rec.name,
                'active': True,
                'categ_id': categ_id,
            }

            if rec.z_drawing_number:
                vals['default_code'] = rec.z_drawing_number
                if 'x_studio_zeichnungsnummer' in ProductTemplate._fields:
                    vals['x_studio_zeichnungsnummer'] = rec.z_drawing_number

            tmpl = ProductTemplate.create(vals)
            created_templates |= tmpl

            prod = tmpl.product_variant_id or (tmpl.product_variant_ids and tmpl.product_variant_ids[0])
            if not prod:
                raise UserError(_(
                    "Für die Produktvorlage %s konnte kein Produktvariant gefunden werden."
                ) % tmpl.display_name)

            rec.z_product_id = prod.id

            if rec.z_index and not rec.z_product_index:
                rec.z_product_index = rec.z_index

        # --- UI feedback (notification) ---
        if not created_templates and not skipped_linked:
            message = _("Es wurden keine Positionen verarbeitet.")
            notif_type = 'warning'
        else:
            parts = []
            if created_templates:
                parts.append(_("Es wurden %s neue Produkte erstellt.") % len(created_templates))
            if skipped_linked:
                parts.append(_("%s Position(en) wurden übersprungen, weil bereits ein Produkt verknüpft ist.") % skipped_linked)
            message = " ".join(parts)
            notif_type = 'success'

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Produkte erstellen'),
                'message': message,
                'type': notif_type,
                'sticky': False,
            }
        }

    # def action_mass_fill_targets(self):
    #     # Mass action: selected lines -> call fill_target_products_for_bom on related captures.
    #     items = self
    #     captures = items.mapped('z_capture_product_id')
    #     processed = 0

    #     for cap in captures:
    #         try:
    #             cap.action_fill_target_products_for_bom()
    #             processed += 1
    #         except Exception:
    #             self.env['ir.logging'].sudo().create({
    #                 'name': 'capture.mass_fill_targets',
    #                 'type': 'server',
    #                 'dbname': self._cr.dbname,
    #                 'level': 'ERROR',
    #                 'message': 'Failed fill_target for capture %s' % cap.id,
    #                 'path': __name__,
    #                 'func': 'action_mass_fill_targets',
    #                 'line': 0,
    #             })

    #     msg = _('Zielprodukte wurden für %s Produkterfassungen gefüllt.') % processed if processed else \
    #         _('Es wurden keine Zielprodukte gefüllt.')

    #     return {
    #         'type': 'ir.actions.client',
    #         'tag': 'display_notification',
    #         'params': {
    #             'title': _('Zielprodukte für Stückliste füllen'),
    #             'message': msg,
    #             'type': 'success' if processed else 'warning',
    #             'sticky': False,
    #         }
    #     }

    # def action_mass_create_boms(self):
    #     # Mass action: selected lines -> create/update BOMs for related captures.
    #     items = self
    #     captures = items.mapped('z_capture_product_id')
    #     processed = 0

    #     for cap in captures:
    #         try:
    #             cap.action_create_bills_of_materials()
    #             processed += 1
    #         except Exception:
    #             self.env['ir.logging'].sudo().create({
    #                 'name': 'capture.mass_create_boms',
    #                 'type': 'server',
    #                 'dbname': self._cr.dbname,
    #                 'level': 'ERROR',
    #                 'message': 'Failed create BOMs for capture %s' % cap.id,
    #                 'path': __name__,
    #                 'func': 'action_mass_create_boms',
    #                 'line': 0,
    #             })

    #     msg = _('Stücklisten wurden für %s Produkterfassungen erstellt/aktualisiert.') % processed if processed else \
    #         _('Es wurden keine Stücklisten erstellt.')

    #     return {
    #         'type': 'ir.actions.client',
    #         'tag': 'display_notification',
    #         'params': {
    #             'title': _('Stücklisten erstellen'),
    #             'message': msg,
    #             'type': 'success' if processed else 'warning',
    #             'sticky': False,
    #         }
    #     }

    def action_mass_create_boms(self):
        """
        Items dropdown button.
        Delegates BOM creation to capture.product
        according to client requirement.
        """

        captures = self.mapped('z_capture_product_id')
        if not captures:
            raise UserError(_("No capture product found for selected items."))

        captures = captures.filtered(lambda c: c)

        created = 0

        for cap in captures:
            if not cap.z_target_product:
                raise UserError(_(
                    "Zielprodukt is not set for capture '%s'.\n"
                    "Please open the capture and select a target product first."
                ) % (cap.display_name or cap.z_name))

            if cap.z_attachment_type != 'bom':
                raise UserError(_(
                    "Capture '%s' is not a BOM type document."
                ) % (cap.display_name or cap.z_name))

            cap.action_create_bills_of_materials()
            created += 1

        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Stücklisten erstellt'),
                'message': _('%s BOM(s) were created successfully.') % created,
                'type': 'success',
                'sticky': False,
            }
        }

    def action_mass_create_mos(self):
        # Mass action: selected lines -> create MOs for related captures and open them in a list view.
        items = self
        captures = items.mapped('z_capture_product_id')

        helper = self.env['capture.manufacture.helpers']
        Mrp = self.env['mrp.production'].sudo()
        mos = Mrp.browse()

        for cap in captures:
            try:
                prod = helper.create_mo_from_capture(cap)
                if prod:
                    mos |= prod
            except Exception:
                self.env['ir.logging'].sudo().create({
                    'name': 'capture.mass_create_mos',
                    'type': 'server',
                    'dbname': self._cr.dbname,
                    'level': 'ERROR',
                    'message': 'Failed create MO for capture %s' % cap.id,
                    'path': __name__,
                    'func': 'action_mass_create_mos',
                    'line': 0,
                })

        if not mos:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Fertigung erstellen'),
                    'message': _('Es wurden keine Fertigungsaufträge erstellt.'),
                    'type': 'warning',
                    'sticky': False,
                }
            }

        # open MO
        return {
            'type': 'ir.actions.act_window',
            'name': _('Manufacturing Orders'),
            'res_model': 'mrp.production',
            'view_mode': 'tree,form',
            'domain': [('id', 'in', mos.ids)],
            'target': 'current',
        }
