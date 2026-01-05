# -*- coding: utf-8 -*-
import logging
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class CaptureManufactureHelpers(models.AbstractModel):
    _name = "capture.manufacture.helpers"
    _description = "Helpers to create BOMs and routings from capture.product"
    _logger = logging.getLogger(__name__)

    def create_bom_from_capture(self, capture_record, component_lines=None, step_lines=None):
        # Create mrp.bom (and optional routing/workcenter steps) for one capture.product.
        # Accepts either a browse_record or an integer id for capture_record.
        # component_lines: list of dict {'z_product_id': id, 'product_qty': float}
        # step_lines: list of dict {'name': str, 'workcenter_id': id|False, 'duration': float, 'is_fixed': bool}
        # Returns the created mrp.bom record.
        
        self = self.with_context(lang=None)
        component_lines = component_lines or []
        step_lines = step_lines or []

        # normalize capture_record (id or record)
        if not capture_record:
            raise UserError(_("Missing capture record"))
        if isinstance(capture_record, (int, str)):
            capture_record = self.env['capture.product'].browse(int(capture_record))
        capture_record = capture_record.sudo()
        if not capture_record.exists():
            raise UserError(_("Capture record not found"))

        # Resolve product template (prefer explicit product_tmpl_id or linked product)
        product_tmpl = False
        if getattr(capture_record, 'product_tmpl_id', False):
            product_tmpl = capture_record.product_tmpl_id
        elif getattr(capture_record, 'z_product_id', False):
            product_tmpl = capture_record.z_product_id.product_tmpl_id
        elif getattr(capture_record, 'z_product_template_id', False):
            product_tmpl = capture_record.z_product_template_id

        # If no product_tmpl found, try sensible fallbacks:
        if not product_tmpl or not product_tmpl.exists():
            # 1) If capture has a drawing_number or name, try to find a product.template by default_code or name
            ProductTemplate = self.env['product.template'].sudo()
            found = False
            # try drawing number (default_code on product.product / product.template custom field)
            drawing = getattr(capture_record, 'z_drawing_number', False) or capture_record.z_name
            if drawing:
                # search product.product default_code then product.template by name
                prod = self.env['product.product'].sudo().search([('default_code', '=', drawing)], limit=1)
                if prod:
                    product_tmpl = prod.product_tmpl_id
                    found = True
                else:
                    tpl = ProductTemplate.search([('name', '=', drawing)], limit=1)
                    if tpl:
                        product_tmpl = tpl
                        found = True
            # 2) If still not found, try first item's mapped product template
            if not found:
                if capture_record.z_capture_product_items:
                    for it in capture_record.z_capture_product_items:
                        p = getattr(it, 'z_product_id', False) or getattr(it, 'product_id', False)
                        if p and p.exists():
                            product_tmpl = p.product_tmpl_id
                            found = True
                            break

            # 3) As final fallback, create a new product.template + product variant
            if not found:
                try:
                    # category fallback
                    categ = self.env['product.category'].search([], limit=1) or self.env['product.category'].create({'name': 'Capture Products'})
                    tpl_vals = {
                        'name': capture_record.z_name or f"Capture {capture_record.id}",
                        'sale_ok': True,
                        'purchase_ok': True,
                        'type': 'consu',
                        'categ_id': categ.id,
                    }
                    product_tmpl = ProductTemplate.create(tpl_vals)
                    # product_template automatically creates a variant; ensure we have variant
                    self._logger.info("Auto-created product.template %s for capture %s", product_tmpl.id, capture_record.id)
                except Exception as e:
                    self._logger.exception("Failed to auto-create product.template for capture %s: %s", capture_record.id, e)
                    raise UserError(_("Capture record has no target product/template assigned"))

        if not product_tmpl or not product_tmpl.exists():
            raise UserError(_("Capture record has no target product/template assigned"))

        Bom = self.env['mrp.bom'].sudo()
        BomLine = self.env['mrp.bom.line'].sudo()

        # create BOM header (product_qty = 1)
        bom_vals = {
            'product_tmpl_id': product_tmpl.id,
            'product_qty': 1.0,
            'type': 'normal',
        }
        bom = Bom.create(bom_vals)

        # create BOM lines
        for cl in component_lines:
            prod_id = cl.get('z_product_id') or cl.get('product_id')
            if not prod_id:
                self._logger.warning("Skipping component with no product id: %s", cl)
                continue
            product = self.env['product.product'].browse(int(prod_id)).sudo()
            if not product.exists():
                self._logger.warning("Component product not found: %s", prod_id)
                continue
            line_vals = {
                'bom_id': bom.id,
                'product_id': product.id,
                'product_qty': float(cl.get('product_qty') or 1.0),
                'product_uom_id': product.uom_id.id or False,
            }
            BomLine.create(line_vals)

        # create routing and routing workcenters if step_lines provided
        if step_lines:
            Routing = self.env['mrp.routing'].sudo()
            RoutingWorkcenter = self.env['mrp.routing.workcenter'].sudo()

            routing = Routing.create({'name': f'Routing for {product_tmpl.display_name}'})
            for idx, sl in enumerate(step_lines, start=1):
                vals = {
                    'routing_id': routing.id,
                    'sequence': idx,
                    'name': sl.get('name') or f"Step {idx}",
                }
                if sl.get('workcenter_id'):
                    vals['workcenter_id'] = sl['workcenter_id']
                if 'time_cycle_manual' in RoutingWorkcenter._fields:
                    vals['time_cycle_manual'] = float(sl.get('duration') or 0.0)
                elif 'time_cycle' in RoutingWorkcenter._fields:
                    vals['time_cycle'] = float(sl.get('duration') or 0.0)
                if 'is_fixed' in RoutingWorkcenter._fields:
                    vals['is_fixed'] = bool(sl.get('is_fixed', False))
                RoutingWorkcenter.create(vals)

            try:
                bom.write({'routing_id': routing.id})
            except Exception:
                try:
                    bom.routing_id = routing.id
                except Exception:
                    self._logger.warning("Could not attach routing to BOM %s", bom.id)

        # record BOM id back to capture (best-effort)
        try:
            capture_record.sudo().write({'z_bom_id': bom.id})
        except Exception as e:
            self._logger.warning("Could not write BOM id back to capture %s: %s", capture_record.id, e)

        return bom
        
    # inside CaptureManufactureHelpers (models.AbstractModel)
    def create_mo_from_capture(self, capture_record, product_qty=None):
        # Create mrp.production for the given capture.product record.
        # Returns created production record (sudo).
        
        self = self.with_context(lang=None)
        if not capture_record:
            raise ValueError("Missing capture record")

        capture = capture_record.sudo()
        # Resolve product to produce
        product = False
        if getattr(capture, 'z_product_id', False):
            product = capture.z_product_id
        elif getattr(capture, 'product_id', False):
            product = capture.product_id
        elif getattr(capture, 'z_bom_id', False) and capture.z_bom_id.product_tmpl_id:
            product = capture.z_bom_id.product_tmpl_id.product_variant_id

        if not product or not product.exists():
            raise ValueError("Capture record has no product assigned to manufacture")

        # Resolve BOM
        bom = False
        if getattr(capture, 'z_bom_id', False) and capture.z_bom_id.exists():
            bom = capture.z_bom_id.sudo()
        else:
            # Try to find a BOM by product template
            Bom = self.env['mrp.bom'].sudo()
            if getattr(product, 'product_tmpl_id', False):
                bom = Bom.search([('product_tmpl_id', '=', product.product_tmpl_id.id)], limit=1)
            if not bom and getattr(product, 'product_tmpl_id', False):
                bom = Bom.search([('product_tmpl_id', '=', product.product_tmpl_id.id), ('type', '=', 'normal')], limit=1)

        if not bom or not bom.exists():
            # We don't raise fatal — caller decides. But generally we prefer to raise so users know.
            raise ValueError("No BOM found for product %s" % (product.display_name,))

        # Determine fields names for mrp.production depending on Odoo version
        Production = self.env['mrp.production'].sudo()
        prod_vals = {
            'product_id': product.id,
            'product_qty': float(product_qty or (getattr(capture, 'z_total_quantity', 1.0) or 1.0)),
            'company_id': capture.z_company_id.id if getattr(capture, 'z_company_id', False) else self.env.company.id,
            'origin': capture.z_name or '',
        }

        # BOM field name tries
        if 'bom_id' in Production._fields:
            prod_vals['bom_id'] = bom.id
        elif 'bill_of_material_id' in Production._fields:
            prod_vals['bill_of_material_id'] = bom.id
        # product uom
        if 'product_uom_id' in Production._fields:
            prod_vals['product_uom_id'] = product.uom_id.id or False
        elif 'product_uom' in Production._fields:
            prod_vals['product_uom'] = product.uom_id.id or False

        # Optionally attach partner or task reference if model has field
        if 'partner_id' in Production._fields and getattr(capture, 'z_partner_id', False):
            prod_vals['partner_id'] = capture.z_partner_id.id

        # Create
        production = Production.create(prod_vals)
        # Optionally write a link back on capture
        try:
            if 'z_mrp_production' in capture._fields:
                capture.sudo().write({'z_mrp_production': production.id})
        except Exception:
            self._logger.warning("Could not write production back to capture %s", capture.id)

        return production
