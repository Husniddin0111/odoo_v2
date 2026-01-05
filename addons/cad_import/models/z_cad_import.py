from odoo import models, fields, api
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class ZCadImportProcessing(models.Model):
    _name = "z_cad_import_processing"
    _description = "CAD Import Processing, Product and BOM Creation"

    z_active = fields.Boolean(string="Aktiv", default=True, help="Deaktivieren um Datensätze zu archivieren")
    z_create_date = fields.Datetime(string="Erstellt am", readonly=True)
    z_create_uid = fields.Many2one('res.users', string="Erstellt von", readonly=True)
    z_description = fields.Char(string="Name") #beschreibung
    z_drawing_number = fields.Char(string="Zeichnungsnummer") #bauteilnummer
    z_quantity = fields.Float(string="Anzahl") #anzahl
    z_object = fields.Char(string="Objekt") #objekt
    z_odoo_default_code = fields.Char(string="Odoo-Artikelnummer") #odoo_artikelnummer
    z_categorie_code = fields.Char(string="Kategorie (Text)") #ategorie_code
    z_product_id = fields.Many2one('product.product', string="Produkt")
    z_product_category_id = fields.Many2one('product.category', string="Produkt-Kategorie")
    z_supplier_id = fields.Many2one('res.partner', string="Lieferant") #lieferant_id
    z_attachment_ids = fields.One2many('ir.attachment', 'res_id', string="Anhänge", domain=[('res_model', '=', 'z_cad_import_processing')])
    z_warning = fields.Char(string="Warnung")
    z_bom = fields.Many2one('mrp.bom', string="Erstellte Stückliste", readonly=True)
    z_bom_target_product_id = fields.Many2one('product.product', string="Zielprodukt für Stückliste", readonly=False)
    z_send_attachments = fields.Boolean(string="Anhänge versenden", default=True, help="Soll bei Bestellungen ein Link zu den Anhängen an Lieferanten mitgesendet werden?")
    
    # New fields for BOM management
    z_mrp_bom_id = fields.Many2one('mrp.bom', string="Stückliste")
    z_mrp_bom_line_id = fields.Many2one('mrp.bom.line', string="Stücklistenposition")
    z_mrp_bom_line_quantity = fields.Float(string="Stückliste Menge", compute="_compute_bom_fields", store=True)
    z_com_tag = fields.Char(string="Kommissionstag")
    z_mrp_bom_line_com_tag = fields.Char(string="Stückliste Kommissionstag", compute="_compute_bom_fields", store=True, readonly=True)

    @api.depends('z_mrp_bom_line_id', 'z_mrp_bom_line_id.product_qty', 'z_mrp_bom_line_id.x_commission_tag')
    def _compute_bom_fields(self):
        """Compute BOM related fields from linked BOM line"""
        for record in self:
            if record.z_mrp_bom_line_id:
                record.z_mrp_bom_line_quantity = record.z_mrp_bom_line_id.product_qty
                # Safely access x_commission_tag as it might be a custom field
                record.z_mrp_bom_line_com_tag = getattr(record.z_mrp_bom_line_id, 'x_commission_tag', False)
            else:
                record.z_mrp_bom_line_quantity = 0.0
                record.z_mrp_bom_line_com_tag = False

    @api.model_create_multi
    def create(self, vals_list):
        """Create records and perform lookups after creation (batch-compatible)"""
        records = super().create(vals_list)
        records._perform_lookups()
        return records

    #used to update records, needed to ensure that the _perform_lookups method is called after creation
    def write(self, vals):
        res = super().write(vals)
        self._perform_lookups()
        return res

    #automated action to automatically fill the following fields on update: z_product_id, z_send_attachments, z_product_category_id, z_warning
    def _perform_lookups(self):
        if self.env.context.get('_lookup_in_progress', False):
            return

        context_with_flag = dict(self.env.context, _lookup_in_progress=True)
        for record in self.with_context(context_with_flag):
            warning = ""
            #product lookup and send_attachments flag
            if record.z_odoo_default_code:
                if len(record.z_odoo_default_code) > 1:
                    product = self.env['product.product'].search([('default_code', '=', record.z_odoo_default_code)], limit=1)
                    if record.z_drawing_number and len(record.z_drawing_number) > 1:
                        template = self.env['product.template'].search([('x_studio_zeichnungsnummer', '=', record.z_drawing_number)])
                        if template:
                            if len(template) > 1:
                                warning += "Mehr als eine Produktvorlage zu dieser Zeichnungsnummer gefunden. "
                            product = template.product_variant_ids[:1]
                    
                    if product:
                        record.z_product_id = product.id
                        # Set z_send_attachments based on product route (Buy route = True, others = False)
                        buy_route = self.env.ref('purchase_stock.route_warehouse0_buy', raise_if_not_found=False)
                        if buy_route and buy_route.id in product.route_ids.ids:
                            record.z_send_attachments = True
                            # Cascade effect: Update product's x_studio_anhnge_versenden field
                            product.product_tmpl_id.x_studio_anhnge_versenden = True
                        else:
                            record.z_send_attachments = False
                            # Cascade effect: Update product's x_studio_anhnge_versenden field
                            product.product_tmpl_id.x_studio_anhnge_versenden = False

            # Check z_send_attachments for newly created products (without z_odoo_default_code)
            if not record.z_odoo_default_code and record.z_product_id:
                # Set z_send_attachments based on product route (Buy route = True, others = False)
                buy_route = self.env.ref('purchase_stock.route_warehouse0_buy', raise_if_not_found=False)
                if buy_route and buy_route.id in record.z_product_id.route_ids.ids:
                    record.z_send_attachments = True
                    # Cascade effect: Update product's x_studio_anhnge_versenden field
                    record.z_product_id.product_tmpl_id.x_studio_anhnge_versenden = True
                else:
                    record.z_send_attachments = False
                    # Cascade effect: Update product's x_studio_anhnge_versenden field
                    record.z_product_id.product_tmpl_id.x_studio_anhnge_versenden = False

            # Kategorie lookup
            if record.z_categorie_code:
                category = self.env['product.category'].search([('complete_name', '=', record.z_categorie_code)], limit=2)
                if len(category) == 1:
                    record.z_product_category_id = category.id
            
            if warning:
                record.z_warning = warning

    #creates new products from the CAD import records and includes information about the product's description, drawing number, and object.
    def create_product_from_cad_import(self):
        for record in self:
            if record.z_product_id:
                prod = record.z_product_id
            else:
                # Validate required fields
                if not record.z_description:
                    error_details = f"Zeichnungsnummer: {record.z_drawing_number or 'Nicht angegeben'}, Objekt: {record.z_object or 'Nicht angegeben'}"
                    raise UserError(f"Beschreibung ist erforderlich für die Produkterstellung. Details: {error_details}")
                
                if not record.z_object:
                    error_details = f"Beschreibung: {record.z_description or 'Ohne Beschreibung'}, Zeichnungsnummer: {record.z_drawing_number or 'Nicht angegeben'}"
                    raise UserError(f"Objekt ist erforderlich für die Produkterstellung. Details: {error_details}")
                  # Check for existing product template with same name and drawing number
                existing_template = self.env['product.template'].search([
                    ('name', '=', record.z_description),
                    ('x_studio_zeichnungsnummer', '=', record.z_drawing_number)
                ], limit=1)
                
                if existing_template and record.z_drawing_number:
                    raise UserError(f"Ein Produkt mit dem Namen '{record.z_description}' und der Zeichnungsnummer '{record.z_drawing_number}' existiert bereits (ID: {existing_template.id}).")
                  # Search for the record that is the target of the z_object field
                  #get parent record to be able to skip product creation if parent already has a product
                parent_record = None
                if record.z_object:
                    level = self.get_level(record.z_object)
                    if level > 0:
                        parent_object = '.'.join(record.z_object.split('.')[:-1])
                        parent_candidates = self.filtered(lambda r: r.z_object == parent_object)
                        if parent_candidates:
                            parent_record = parent_candidates[:1]

                #create product
                if parent_record and parent_record.z_odoo_default_code:
                    # Skip product creation - parent already has a product
                    continue
                else:
                    tmpl = self.env['product.template'].create({
                        'name': record.z_description,
                        'x_studio_zeichnungsnummer': record.z_drawing_number,
                        'active': True,
                        'x_studio_anhnge_versenden': record.z_send_attachments,
                        'default_code': record.z_drawing_number if record.z_drawing_number else None,
                    })
                
                    prod = self.env['product.product'].search([('product_tmpl_id', '=', tmpl.id)], limit=1)
                    # Check if at least one other record exists that starts with this record's object prefix
                    if record.z_object:
                        object_prefix = record.z_object if record.z_object.endswith('.') else record.z_object + '.'
                        same_object = self.env['z_cad_import_processing'].search_count([
                            ('id', '!=', record.id),
                            ('z_object', 'ilike', f"{object_prefix}%")
                        ]) > 0
                    else:
                        same_object = False

                # Set the CAD import object field
                if record.z_object:
                    prod.z_cad_import_object = record.z_object

                # Set routes based on whether the record represents an assembly (has children)
                manufacture_route = self.env.ref('mrp.route_warehouse0_manufacture', raise_if_not_found=False)
                mto_route = self.env.ref('stock.route_warehouse0_mto', raise_if_not_found=False)
                buy_route = self.env.ref('purchase_stock.route_warehouse0_buy', raise_if_not_found=False)

                if same_object and manufacture_route and mto_route:
                    # Assemblies/sub-assemblies: Manufacture + MTO
                    prod.write({'route_ids': [(6, 0, [manufacture_route.id, mto_route.id])]})
                elif not same_object and buy_route:
                    # Leaf components: Buy
                    prod.write({'route_ids': [(6, 0, [buy_route.id])]})
                record.z_product_id = prod.id



            # Create supplier info if z_supplier_id is filled
            if record.z_supplier_id:                # Check if supplier info already exists for this product and supplier
                existing_supplier_info = self.env['product.supplierinfo'].search([
                    ('partner_id', '=', record.z_supplier_id.id),
                    ('product_id', '=', record.z_product_id.id)
                ], limit=1)
                
                if not existing_supplier_info:
                    # Create new supplier info record
                    supplier_info = self.env['product.supplierinfo'].create({
                        'partner_id': record.z_supplier_id.id,
                        'product_id': record.z_product_id.id,
                        'product_tmpl_id': record.z_product_id.product_tmpl_id.id,
                    })
                    
                    # Add the supplier info to the product's x_variant_seller_ids_variant field
                    prod.write({
                        'x_variant_seller_ids_variant': [(4, supplier_info.id)]
                    })

            #add attachments to product
            for attachment in record.z_attachment_ids:
                # Post to chatter (existing functionality)
                prod.message_post(attachment_ids=[attachment.id])
                
                # Also ensure attachment appears in Anhänge tab by setting custom fields
                if attachment.res_model == 'z_cad_import_processing':
                    # Update the attachment to link to the product and set required fields
                    attachment.write({
                        'res_model': 'product.template',
                        'res_id': prod.product_tmpl_id.id,
                        'x_doc_type': self._get_document_type_id(),  # ID for "Zeichnungen und Schemas"
                        'x_valid_until': '2999-12-31',  # Gültig bis: 31.12.2999
                        'x_product_template': prod.product_tmpl_id.id,  # Link to product template
                    })

    #helper function to determine the level of an object based on the number of dots in its name
    def get_level(self, object_field):
        return object_field.count('.')

    #creates a target product for each record based on the z_object field, which is used to determine the parent-child relationship in the BOM structure.
    def create_bom_target_product(self):
        records_by_level = sorted(self, key=lambda r: self.get_level(r.z_object))
        for record in records_by_level:
            level = self.get_level(record.z_object)
            parent_objekt = '.'.join(record.z_object.split('.')[:-1]) if level > 0 else None
            if parent_objekt:
                parent_record = self.filtered(lambda r: r.z_object == parent_objekt)
                if parent_record:
                    record.z_bom_target_product_id = parent_record.z_product_id.id
        return records_by_level

    #creates boms
    def create_bills_of_materials(self):
        """
        Server action function to create bills of materials.
        Loops through all records and:
        - If a BOM exists for z_bom_target_product_id, adds a BOM line with z_product_id and z_quantity
        - If no BOM exists, creates a new BOM with z_bom_target_product_id as product_id and its template
        - Archives all processed records after successful completion
        """
        for record in self:
            # Skip records without z_bom_target_product_id
            if not record.z_bom_target_product_id:
                continue
            
            # Skip early if parent has an Odoo-Artikelnummer (must run before product validation)
            parent_record = None
            if record.z_object:
                level = self.get_level(record.z_object)
                if level > 0:
                    parent_object = '.'.join(record.z_object.split('.')[:-1])
                    parent_candidates = self.filtered(lambda r: r.z_object == parent_object)
                    if parent_candidates:
                        parent_record = parent_candidates[:1]

            if parent_record and parent_record.z_odoo_default_code:
                # Parent already references an Odoo item; ignore this component
                continue
            
            # Check for missing z_product_id
            if not record.z_product_id:
                raise UserError(f"Produkt ist nicht gefüllt für Datensatz: {record.z_description or record.z_drawing_number or 'Unbekannt'}")
            
            # Check if a BOM already exists for the target product
            existing_boms = self.env['mrp.bom'].search([
                ('product_id', '=', record.z_bom_target_product_id.id)
            ])
              # Raise UserError if more than one BOM exists for the target product
            if len(existing_boms) > 1:
                raise UserError(f"Mehr als eine Stückliste für Produkt '{record.z_bom_target_product_id.name}' gefunden. Bitte korrigieren Sie dies vor dem Fortfahren.")
              #do a search in all other selected records. see if there are any records that start with the same z_object, and have the same Zielprodukt
            
            related_records = None
            # Search for other records with same z_object prefix and same target product
            if record.z_object and record.z_bom_target_product_id:
                # Use dot-delimited hierarchy for prefix matching (e.g., '1.2.' matches children of '1.2')
                object_prefix = record.z_object if record.z_object.endswith('.') else record.z_object + '.'
                
                # Search in all other selected records (excluding current record)
                related_records = self.filtered(lambda r: 
                    r.id != record.id and  # Exclude current record
                    r.z_object and  # Must have z_object field
                    r.z_bom_target_product_id and  # Must have target product
                    r.z_object.startswith(object_prefix) and  # Same z_object prefix
                    r.z_bom_target_product_id.id == record.z_bom_target_product_id.id  # Same target product
                )
                  # Log or process the related records if found
                if related_records:
                    _logger.info(f"Found {len(related_records)} related records for {record.z_object} with target product {record.z_bom_target_product_id.name}")
                    # You can add additional processing here for the related records

            # Always add the component to the target BOM (subassemblies included)
            existing_bom = existing_boms[0] if existing_boms else None

            if existing_bom:
                # BOM exists - add a BOM line (allow duplicates deliberately)
                new_bom_line = self.env['mrp.bom.line'].create({
                    'bom_id': existing_bom.id,
                    'product_id': record.z_product_id.id,
                    'product_qty': record.z_quantity,
                    'x_commission_tag': record.z_com_tag,
                })
                
                # Fill z_mrp_bom_id and z_mrp_bom_line_id for the current record
                record.z_mrp_bom_id = existing_bom.id
                record.z_mrp_bom_line_id = new_bom_line.id
            else:
                # No BOM exists - create a new one
                new_bom = self.env['mrp.bom'].create({
                    'product_tmpl_id': record.z_bom_target_product_id.product_tmpl_id.id,
                    'product_id': record.z_bom_target_product_id.id,
                })
                # Add the current product as the first BOM line
                new_bom_line = self.env['mrp.bom.line'].create({
                    'bom_id': new_bom.id,
                    'product_id': record.z_product_id.id,
                    'product_qty': record.z_quantity,
                    'x_commission_tag': record.z_com_tag,
                })
                # Update the z_bom field on related records
                target_records = self.search([('z_product_id', '=', record.z_bom_target_product_id.id)])
                for target_record in target_records:
                    target_record.z_bom = new_bom.id
                
                # Fill z_mrp_bom_id and z_mrp_bom_line_id for the current record
                record.z_mrp_bom_id = new_bom.id
                record.z_mrp_bom_line_id = new_bom_line.id
        
        # Archive all processed records after successful completion
        self.write({'z_active': False})

    def _get_document_type_id(self):
        """Get the document type ID for 'Zeichnungen und Schemas'"""
        doc_type = self.env['x_bb_doctype'].search([
            ('x_name', '=', 'Zeichnungen und Schemas')
        ], limit=1)
        
        if not doc_type:
            # Fallback to ID 5 if the name doesn't match exactly
            doc_type = self.env['x_bb_doctype'].browse(5)
            if not doc_type.exists():
                _logger.warning("Document type 'Zeichnungen und Schemas' not found. Using default ID 5.")
                return 5
        
        return doc_type.id

    def _validate_bom_action_preconditions(self):
        """Validate preconditions for BOM-related server actions"""
        for record in self:
            # Check if BOM field is filled
            if not record.z_mrp_bom_id:
                raise UserError(f"Das Feld 'Stückliste' ist nicht gefüllt für Datensatz: {record.z_description or record.z_drawing_number or 'Unbekannt'}")
            
            # Check if product field is filled
            if not record.z_product_id:
                raise UserError(f"Das Feld 'Produkt' ist nicht gefüllt für Datensatz: {record.z_description or record.z_drawing_number or 'Unbekannt'}")
        
        # Check if all records have the same BOM
        bom_ids = self.mapped('z_mrp_bom_id')
        if len(bom_ids) > 1:
            raise UserError(f"Alle ausgewählten Datensätze müssen die gleiche Stückliste haben. Gefunden: {len(bom_ids)} verschiedene Stücklisten.")

    def load_bom_lines(self):
        """
        Server action A: Load BOM lines
        Tries to assign a BOM line from z_mrp_bom_id to each record based on:
        1. Product must match (mandatory)
        2. Commission tag identical (mandatory if set on record or BOM line)
        3. Quantity identical (optional)
        """
        self._validate_bom_action_preconditions()
        
        for record in self:
            if not record.z_mrp_bom_id:
                continue
            
            # Get all BOM lines from the linked BOM
            bom_lines = self.env['mrp.bom.line'].search([('bom_id', '=', record.z_mrp_bom_id.id)])
            
            # Filter by product (mandatory criterion)
            matching_lines = bom_lines.filtered(lambda l: l.product_id == record.z_product_id)
            
            if not matching_lines:
                _logger.warning(f"No matching BOM line found for product {record.z_product_id.name} in record {record.id}")
                continue
            
            # Filter by commission tag (mandatory if either record or BOM line has a commission tag)
            # Only match if commission tags are identical (both empty or both same value)
            matching_lines = matching_lines.filtered(
                lambda l: (l.x_commission_tag or '') == (record.z_com_tag or '')
            )
            
            if not matching_lines:
                _logger.warning(f"No matching BOM line found for product {record.z_product_id.name} with commission tag '{record.z_com_tag}' in record {record.id}")
                continue
            
            # If still multiple matches, try to narrow down by quantity
            if len(matching_lines) > 1 and record.z_quantity:
                quantity_matches = matching_lines.filtered(lambda l: l.product_qty == record.z_quantity)
                if quantity_matches:
                    matching_lines = quantity_matches
            
            # Assign the best match (first one if multiple remain)
            if matching_lines:
                record.z_mrp_bom_line_id = matching_lines[0].id
                _logger.info(f"Assigned BOM line {matching_lines[0].id} to record {record.id}")

    def output_missing_bom_lines(self):
        """
        Server action B: Output missing BOM lines
        Shows which BOM lines are not linked in the selected records
        """
        self._validate_bom_action_preconditions()
        
        # Get the BOM (already validated that all records have the same one)
        bom = self[0].z_mrp_bom_id
        
        # Get all BOM lines for this BOM
        all_bom_lines = self.env['mrp.bom.line'].search([('bom_id', '=', bom.id)])
        
        # Get linked BOM lines in selected records
        linked_bom_lines = self.mapped('z_mrp_bom_line_id')
        
        # Find missing BOM lines
        missing_bom_lines = all_bom_lines - linked_bom_lines
        
        if not missing_bom_lines:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': 'Keine fehlenden Positionen',
                    'message': 'Alle Stücklistenpositionen sind in den ausgewählten Datensätzen verlinkt.',
                    'type': 'success',
                    'sticky': False,
                }
            }
        
        # Build message with missing lines
        message = f"Folgende Stücklistenpositionen fehlen ({len(missing_bom_lines)}):\n\n"
        for line in missing_bom_lines:
            message += f"- {line.product_id.name} (Menge: {line.product_qty})\n"
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Fehlende Stücklistenpositionen',
                'message': message,
                'type': 'warning',
                'sticky': True,
            }
        }

    def update_bom(self):
        """
        Server action C: Update BOM
        - Duplicates and archives the BOM with a log note
        - Updates or creates BOM lines based on records
        - Handles records with same product and commission tag
        - Deletes unlinked BOM lines
        - Sets z_active to False for processed records
        """
        self._validate_bom_action_preconditions()
        
        # Get the BOM (already validated that all records have the same one)
        bom = self[0].z_mrp_bom_id
        
        # Duplicate and archive the BOM
        duplicate_bom = bom.copy()
        duplicate_bom.active = False
        
        # Add log note to archived BOM
        duplicate_bom.message_post(
            body=f"Dies ist ein Duplikat der Stückliste mit ID {bom.id}. "
                 f"Diese Stückliste wurde zur Dokumentation aufgrund einer Stücklistenaktualisierung archiviert."
        )
        
        # Group records by product and commission tag
        record_groups = {}
        for record in self:
            # Skip records with quantity <= 0
            if record.z_quantity <= 0:
                raise UserError(f"Die Menge ist <= 0 für Datensatz: {record.z_description or record.z_drawing_number or 'Unbekannt'}")
            
            key = (record.z_product_id.id, record.z_com_tag or '')
            if key not in record_groups:
                record_groups[key] = []
            record_groups[key].append(record)
        
        # Process each group
        processed_bom_line_ids = []
        for (product_id, com_tag), records_in_group in record_groups.items():
            # Check if records in this group have different BOM lines linked
            linked_bom_lines = set(r.z_mrp_bom_line_id.id for r in records_in_group if r.z_mrp_bom_line_id)
            
            # If multiple different BOM lines, treat each separately
            if len(linked_bom_lines) > 1:
                for record in records_in_group:
                    self._process_single_record(record, bom, processed_bom_line_ids)
            else:
                # Treat as one record - use first record as representative
                representative = records_in_group[0]
                
                # Calculate total quantity by summing all records in the group
                total_quantity = sum(r.z_quantity for r in records_in_group)
                
                if representative.z_mrp_bom_line_id:
                    # Update existing BOM line
                    bom_line = representative.z_mrp_bom_line_id
                    
                    # Update quantity with the summed total
                    if bom_line.product_qty != total_quantity:
                        bom_line.product_qty = total_quantity
                    
                    # Update commission tag if changed
                    if hasattr(bom_line, 'x_commission_tag') and bom_line.x_commission_tag != representative.z_com_tag:
                        bom_line.x_commission_tag = representative.z_com_tag
                    
                    processed_bom_line_ids.append(bom_line.id)
                else:
                    # Create new BOM line with the summed total quantity
                    new_bom_line = self.env['mrp.bom.line'].create({
                        'bom_id': bom.id,
                        'product_id': representative.z_product_id.id,
                        'product_qty': total_quantity,
                        'x_commission_tag': representative.z_com_tag,
                    })
                    
                    # Link the new BOM line to all records in this group
                    for record in records_in_group:
                        record.z_mrp_bom_line_id = new_bom_line.id
                    
                    processed_bom_line_ids.append(new_bom_line.id)
                
                # Set z_active to False for all records in this group
                for record in records_in_group:
                    record.z_active = False
        
        # Delete BOM lines that are not linked to any of the selected records
        all_bom_lines = self.env['mrp.bom.line'].search([('bom_id', '=', bom.id)])
        for bom_line in all_bom_lines:
            if bom_line.id not in processed_bom_line_ids:
                bom_line.unlink()

    def _process_single_record(self, record, bom, processed_bom_line_ids):
        """Helper method to process a single record for BOM update"""
        if record.z_mrp_bom_line_id:
            # Update existing BOM line
            bom_line = record.z_mrp_bom_line_id
            
            # Update quantity if changed
            if bom_line.product_qty != record.z_quantity:
                bom_line.product_qty = record.z_quantity
            
            # Update commission tag if changed
            if hasattr(bom_line, 'x_commission_tag') and bom_line.x_commission_tag != record.z_com_tag:
                bom_line.x_commission_tag = record.z_com_tag
            
            processed_bom_line_ids.append(bom_line.id)
        else:
            # Create new BOM line
            new_bom_line = self.env['mrp.bom.line'].create({
                'bom_id': bom.id,
                'product_id': record.z_product_id.id,
                'product_qty': record.z_quantity,
                'x_commission_tag': record.z_com_tag,
            })
            
            record.z_mrp_bom_line_id = new_bom_line.id
            processed_bom_line_ids.append(new_bom_line.id)
        
        # Set z_active to False
        record.z_active = False
