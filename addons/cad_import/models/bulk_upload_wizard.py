from odoo import models, fields, api
from odoo.exceptions import UserError
import logging
import os
import re

_logger = logging.getLogger(__name__)

class BulkUploadWizard(models.TransientModel):
    _name = "bulk.upload.wizard"
    _description = "Bulk CAD Drawing Upload Wizard"

    # File upload fields
    uploaded_files = fields.Many2many('ir.attachment', string="Upload CAD Files")
    
    # Processing fields
    file_validation_ids = fields.One2many('bulk.upload.file.validation', 'wizard_id', string="File Validations")
    
    # Status fields
    state = fields.Selection([
        ('upload', 'Upload Files'),
        ('validate', 'Validate Files'),
        ('confirm', 'Confirm Upload')
    ], default='upload', string="Status")
    
    # Computed fields for smart summary
    valid_files_count = fields.Integer(string="Valid Files Count", compute='_compute_file_counts', store=False)
    mappable_files_count = fields.Integer(string="Mappable Files Count", compute='_compute_file_counts', store=False)
    error_files_count = fields.Integer(string="Error Files Count", compute='_compute_file_counts', store=False)
    total_files_count = fields.Integer(string="Total Files Count", compute='_compute_file_counts', store=False)
    
    # UI state fields
    upload_rules_expanded = fields.Boolean(string="Upload Rules Expanded", default=False)
    
    @api.depends('file_validation_ids', 'file_validation_ids.is_valid')
    def _compute_file_counts(self):
        """Compute file counts for smart summary display"""
        for record in self:
            validations = record.file_validation_ids
            # Add safety check to ensure records exist
            if validations:
                record.valid_files_count = len(validations.filtered(lambda r: r.exists() and r.is_valid))
                record.mappable_files_count = len(validations.filtered(lambda r: r.exists() and not r.is_valid))
                record.error_files_count = len(validations.filtered(lambda r: r.exists() and not r.is_valid))
                record.total_files_count = len(validations)
            else:
                record.valid_files_count = 0
                record.mappable_files_count = 0
                record.error_files_count = 0
                record.total_files_count = 0
    
    # Allowed file extensions with MIME types
    ALLOWED_EXTENSIONS = {
        '.pdf': 'application/pdf',
        '.dxf': 'application/dxf',
        '.stp': 'application/step',
        '.step': 'application/step',
        '.iam': 'application/iam',
        '.ipt': 'application/ipt',
        '.idw': 'application/idw'
    }
    
    # File size limits (in bytes) - 50MB default
    MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
    
    @api.model_create_multi
    def create(self, vals_list):
        """Override create to handle file validation after creation (batch-compatible)"""
        records = super().create(vals_list)
        # No automatic validation - let user control when to process files
        # Validation only happens when user clicks "Process Files" button
        return records
    
    def write(self, vals):
        """Override write to handle file validation when files are added/removed"""
        result = super().write(vals)
        
        # No automatic validation - let user control when to process files
        # Validation only happens when user clicks "Process Files" button
        
        return result
    
    def action_process_uploaded_files(self):
        """Action to process uploaded files and move to validation state"""
        self.ensure_one()
        
        _logger.info(f"Processing uploaded files. Current state: {self.state}, Files count: {len(self.uploaded_files)}")
        
        if not self.uploaded_files:
            raise UserError("Please upload some files first.")
        
        # Validate files and move to next state
        result = self._validate_uploaded_files()
        
        _logger.info(f"Validation completed. New state: {self.state}")
        
        return result
    
    def _validate_uploaded_files(self):
        """Validate uploaded files and create validation records"""
        self.ensure_one()
        
        if not self.uploaded_files:
            raise UserError("No files to validate. Please upload some files first.")
        
        # Clear existing validations
        self.file_validation_ids.unlink()
        
        validation_records = []
        
        for attachment in self.uploaded_files:
            validation_record = self._validate_single_file(attachment)
            if validation_record:
                validation_records.append(validation_record)
        
        # Create validation records
        if validation_records:
            self.env['bulk.upload.file.validation'].create(validation_records)
        
        # Update state
        self.state = 'validate'
        
        # Return action to refresh the view
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'bulk.upload.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
    
    def _validate_single_file(self, attachment):
        """Validate a single file and return validation record data"""
        # Get file information
        file_name = attachment.name or attachment.datas_fname or ''
        file_size = len(attachment.datas) if attachment.datas else 0
        file_ext = os.path.splitext(file_name)[1].lower()
        
        # Check file size
        if file_size > self.MAX_FILE_SIZE:
            return {
                'wizard_id': self.id,
                'attachment_id': attachment.id,
                'file_name': file_name,
                'drawing_number': '',
                'is_valid': False,
                'error_message': f"File size ({self._format_file_size(file_size)}) exceeds maximum allowed size ({self._format_file_size(self.MAX_FILE_SIZE)})",
                'product_id': False,
                'file_size': file_size
            }
        
        # Validate file extension
        if file_ext not in self.ALLOWED_EXTENSIONS:
            return {
                'wizard_id': self.id,
                'attachment_id': attachment.id,
                'file_name': file_name,
                'drawing_number': '',
                'is_valid': False,
                'error_message': f"File type '{file_ext}' is not supported. Allowed types: {', '.join(self.ALLOWED_EXTENSIONS.keys())}",
                'product_id': False,
                'file_size': file_size
            }
        
        # Extract drawing number with improved logic
        drawing_number = self._extract_drawing_number(file_name)
        if not drawing_number:
            return {
                'wizard_id': self.id,
                'attachment_id': attachment.id,
                'file_name': file_name,
                'drawing_number': '',
                'is_valid': False,
                'error_message': "Could not extract drawing number from filename. Expected format: 7562.00.000.pdf",
                'product_id': False,
                'file_size': file_size
            }
        
        # Search for product with matching drawing number
        product = self.env['product.template'].search([
            ('x_studio_zeichnungsnummer', '=', drawing_number)
        ], limit=1)
        
        if product:
            # Product found - create validation record
            return {
                'wizard_id': self.id,
                'attachment_id': attachment.id,
                'file_name': file_name,
                'drawing_number': drawing_number,
                'is_valid': True,
                'error_message': '',
                'product_id': product.id,
                'file_size': file_size
            }
        else:
            # Product not found - create validation record with error
            return {
                'wizard_id': self.id,
                'attachment_id': attachment.id,
                'file_name': file_name,
                'drawing_number': drawing_number,
                'is_valid': False,
                'error_message': f"No product found with drawing number '{drawing_number}'",
                'product_id': False,
                'file_size': file_size
            }
    
    def _extract_drawing_number(self, filename):
        """Extract drawing number from filename with improved logic for multiple formats"""
        if not filename:
            return False
        
        # Remove file extension
        name_without_ext = os.path.splitext(filename)[0]
        
        # Try multiple patterns for different filename formats
        patterns = [
            # Pattern 1: 4 digits + . + 2 digits + . + 3 digits (e.g., 7562.00.000)
            r'^(\d{4}\.\d{2}\.\d{3})',
            # Pattern 2: 5 digits + - + 6 digits (e.g., 27790-120601)
            r'^(\d{5}-\d{6})',
            # Pattern 3: 4 digits + - + 2 digits + - + 3 digits (e.g., 7562-00-000)
            r'^(\d{4}-\d{2}-\d{3})',
            # Pattern 4: 4 digits + _ + 2 digits + _ + 3 digits (e.g., 7562_00_000)
            r'^(\d{4}_\d{2}_\d{3})',
            # Pattern 5: 4 digits + 2 digits + 3 digits (e.g., 756200000)
            r'^(\d{4}\d{2}\d{3})',
            # Pattern 6: 5 digits + 6 digits (e.g., 27790120601)
            r'^(\d{5}\d{6})',
        ]
        
        for pattern in patterns:
            match = re.match(pattern, name_without_ext)
            if match:
                return match.group(1)
        
        # Fallback: try to extract any sequence of digits and separators that looks like a drawing number
        # Look for patterns like: digits-separator-digits-separator-digits
        fallback_pattern = r'^(\d+[.\-_]\d+[.\-_]\d+)'
        match = re.match(fallback_pattern, name_without_ext)
        if match:
            return match.group(1)
        
        # Last resort: try first 12-15 characters if they contain digits and separators
        if len(name_without_ext) >= 12:
            potential_drawing = name_without_ext[:15]  # Increased to 15 for longer patterns
            # Check if it contains separators and digits in expected format
            if re.search(r'\d+[.\-_]\d+[.\-_]\d+', potential_drawing):
                return potential_drawing
        
        return False
    
    def _format_file_size(self, size_bytes):
        """Format file size in human readable format"""
        if size_bytes == 0:
            return "0B"
        
        size_names = ["B", "KB", "MB", "GB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        
        return f"{size_bytes:.1f}{size_names[i]}"
    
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
    

    

    

    
    def action_confirm_upload(self):
        """Confirm and process the upload"""
        self.ensure_one()
        
        # Validate that all files are properly mapped
        invalid_files = self.file_validation_ids.filtered(lambda r: not r.is_valid and not r.product_id)
        if invalid_files:
            raise UserError(f"Cannot proceed. {len(invalid_files)} file(s) are not mapped to products.")
        
        # Process valid files
        success_count = 0
        for validation in self.file_validation_ids.filtered(lambda r: r.is_valid or r.product_id):
            try:
                # Create attachment on the product
                product = validation.product_id
                if product:
                    # Create the attachment with minimal required fields for chatter
                    attachment_data = {
                        'name': validation.file_name,
                        'datas': validation.attachment_id.datas,
                        'res_model': 'product.template',
                        'res_id': product.id,
                        'type': 'binary',
                        # Add custom fields for Anhänge tab
                        'x_doc_type': self._get_document_type_id(),  # ID for "Zeichnungen und Schemas"
                        'x_valid_until': '2999-12-31',  # Gültig bis: 31.12.2999
                        'x_product_template': product.id,  # Link to product template
                    }
                    
                    # Create attachment for chatter display (simplified approach)
                    _logger.info(f"Creating attachment for file: {validation.file_name}")
                    
                    # Create the attachment
                    new_attachment = self.env['ir.attachment'].create(attachment_data)
                    
                    # Also post message to product chatter for visibility
                    product.message_post(attachment_ids=[new_attachment.id])
                    
                    success_count += 1
                    
            except Exception as e:
                _logger.error(f"Failed to process file {validation.file_name}: {str(e)}")
                raise UserError(f"Failed to process file {validation.file_name}: {str(e)}")
        
        # Update state and refresh the view to show confirmation stage
        self.state = 'confirm'
        
        # Return action to refresh the wizard view and show the confirmation stage
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'bulk.upload.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
    
    def action_ok(self):
        """Close the wizard after successful upload"""
        self.ensure_one()
        return {'type': 'ir.actions.act_window_close'}
    
    def action_reset(self):
        """Reset wizard to initial state (from validate stage)"""
        self.ensure_one()
        self.state = 'upload'
        self.file_validation_ids.unlink()
        
        # Return action to refresh the wizard view and show upload state
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'bulk.upload.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
    
    def action_reset_upload(self):
        """Reset upload stage - clear files and start fresh"""
        self.ensure_one()
        # Clear uploaded files
        self.uploaded_files = [(5, 0, 0)]  # Clear all files
        # Clear any existing validations
        self.file_validation_ids.unlink()
        # Reset rules expansion state
        self.upload_rules_expanded = False
        
        # Return action to refresh the wizard view
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'bulk.upload.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    def action_remove_error_files(self):
        """Remove all files that are not valid (including mappable files)"""
        self.ensure_one()
        
        # Find all files that are not valid (including mappable files that need manual mapping)
        invalid_files = self.file_validation_ids.filtered(lambda r: not r.is_valid)
        
        if not invalid_files:
            raise UserError("No invalid files to remove.")
        
        # Store the count before removal
        removed_count = len(invalid_files)
        
        # Remove invalid files
        invalid_files.unlink()
        
        # Force recompute of file counts
        self._compute_file_counts()
        
        # If no more validations, go back to upload state
        if not self.file_validation_ids:
            self.state = 'upload'
        
        # Return action to refresh the wizard view (notification will be shown by the view refresh)
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'bulk.upload.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
    
    def action_toggle_upload_rules(self):
        """Toggle the display of detailed file processing rules (Upload stage)"""
        self.ensure_one()
        self.upload_rules_expanded = not self.upload_rules_expanded
        
        # Return action to refresh the view and keep it open
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'bulk.upload.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }


class BulkUploadFileValidation(models.TransientModel):
    _name = "bulk.upload.file.validation"
    _description = "File Validation Record for Bulk Upload"
    
    wizard_id = fields.Many2one('bulk.upload.wizard', string="Wizard")
    attachment_id = fields.Many2one('ir.attachment', string="Attachment")
    
    file_name = fields.Char(string="File Name", readonly=True)
    drawing_number = fields.Char(string="Drawing Number", readonly=True)
    is_valid = fields.Boolean(string="Is Valid", readonly=True)
    error_message = fields.Text(string="Error Message", readonly=True)
    
    product_id = fields.Many2one('product.template', string="Mapped Product")
    file_size = fields.Integer(string="File Size (bytes)", readonly=True)
    
    @api.onchange('product_id')
    def _onchange_product_id(self):
        """Update validation status when product is mapped"""
        if self.product_id:
            self.is_valid = True
            self.error_message = ''
        else:
            self.is_valid = False
            self.error_message = 'No product selected'
    
    def action_search_product(self):
        """Open product search wizard for manual mapping"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Search Product',
            'res_model': 'bulk.upload.product.search',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_wizard_id': self.wizard_id.id,
                'default_validation_id': self.id,
                'default_search_term': self.drawing_number  # Pre-fill with drawing number
            }
        }
    
    def action_remove_file(self):
        """Remove this file from the validation list and optionally from uploads"""
        self.ensure_one()
        
        # Store the wizard reference before unlinking
        wizard = self.wizard_id
        file_name = self.file_name  # Store filename for notification
        
        # Remove the validation record
        self.unlink()
        
        # Check if we need to go back to upload state
        if not wizard.file_validation_ids:
            wizard.state = 'upload'
        
        # Return action to refresh the wizard view (notification will be shown by the view refresh)
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'bulk.upload.wizard',
            'res_id': wizard.id,
            'view_mode': 'form',
            'target': 'new',
        }


class BulkUploadProductSearch(models.TransientModel):
    _name = "bulk.upload.product.search"
    _description = "Product Search for Bulk Upload Mapping"
    
    wizard_id = fields.Many2one('bulk.upload.wizard', string="Wizard")
    validation_id = fields.Many2one('bulk.upload.file.validation', string="File Validation")
    
    search_term = fields.Char(string="Search Term", help="Search by product name, drawing number, or internal reference")
    search_results = fields.Many2many('product.template', string="Search Results")
    selected_product_id = fields.Many2one('product.template', string="Selected Product")
    
    # Search filters
    search_by_name = fields.Boolean(string="Search by Name", default=True)
    search_by_drawing = fields.Boolean(string="Search by Drawing Number", default=True)
    search_by_code = fields.Boolean(string="Search by Internal Reference", default=True)
    search_by_category = fields.Boolean(string="Search by Category", default=False)
    
    # Advanced search options
    category_id = fields.Many2one('product.category', string="Filter by Category")
    active_only = fields.Boolean(string="Active Products Only", default=True)
    
    @api.model_create_multi
    def create(self, vals_list):
        """Override create to automatically perform search if search_term is provided (batch-compatible)"""
        records = super().create(vals_list)
        
        # If search_term is provided, automatically perform search
        for record in records:
            if record.search_term and len(record.search_term) >= 2:
                record._perform_search()
        
        return records
    
    def _perform_search(self):
        """Perform the actual product search with filters"""
        if not self.search_term:
            self.search_results = False
            return
        
        # Build search domain
        domain = []
        
        # Add search conditions based on selected filters
        if self.search_by_name:
            domain.append(('name', 'ilike', self.search_term))
        
        if self.search_by_drawing:
            domain.append(('x_studio_zeichnungsnummer', 'ilike', self.search_term))
        
        if self.search_by_code:
            domain.append(('default_code', 'ilike', self.search_term))
        
        if self.search_by_category:
            domain.append(('categ_id.name', 'ilike', self.search_term))
        
        # Combine search conditions with OR
        if len(domain) > 1:
            domain = ['|'] * (len(domain) - 1) + domain
        
        # Add additional filters
        if self.category_id:
            domain.append(('categ_id', '=', self.category_id.id))
        
        if self.active_only:
            domain.append(('active', '=', True))
        
        # Perform search with increased limit for better results
        products = self.env['product.template'].search(domain, limit=100)
        
        # Sort results by relevance (exact matches first)
        sorted_products = self._sort_by_relevance(products, self.search_term)
        
        # Clear previous selection when search results change
        self.selected_product_id = False
        
        # Assign search results using proper Many2many syntax
        if sorted_products:
            product_ids = [p.id for p in sorted_products[:50]]
            self.search_results = [(6, 0, product_ids)]  # Replace all with new results
        else:
            self.search_results = [(5, 0, 0)]  # Clear results if no products found
    
    def _sort_by_relevance(self, products, search_term):
        """Sort products by relevance to search term"""
        def relevance_score(product):
            score = 0
            
            # Exact matches get highest score
            if product.name.lower() == search_term.lower():
                score += 100
            elif product.x_studio_zeichnungsnummer and product.x_studio_zeichnungsnummer.lower() == search_term.lower():
                score += 100
            elif product.default_code and product.default_code.lower() == search_term.lower():
                score += 100
            
            # Starts with search term gets high score
            elif product.name.lower().startswith(search_term.lower()):
                score += 50
            elif product.x_studio_zeichnungsnummer and product.x_studio_zeichnungsnummer.lower().startswith(search_term.lower()):
                score += 50
            elif product.default_code and product.default_code.lower().startswith(search_term.lower()):
                score += 50
            
            # Contains search term gets medium score
            elif search_term.lower() in product.name.lower():
                score += 25
            elif product.x_studio_zeichnungsnummer and search_term.lower() in product.x_studio_zeichnungsnummer.lower():
                score += 25
            elif product.default_code and search_term.lower() in product.default_code.lower():
                score += 25
            
            # Shorter names get slight preference
            score += max(0, 20 - len(product.name))
            
            return score
        
        return sorted(products, key=relevance_score, reverse=True)
    
    def action_select_product(self):
        """Select a product and update the validation record"""
        self.ensure_one()
        
        if not self.selected_product_id:
            raise UserError("Please select a product first.")
        
        if not self.validation_id:
            raise UserError("No validation record found.")
        
        # Update the validation record with the selected product
        self.validation_id.write({
            'product_id': self.selected_product_id.id,
            'is_valid': True,
            'error_message': ''
        })
        
        # Return to the main wizard to show the updated state
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'bulk.upload.wizard',
            'res_id': self.wizard_id.id,
            'view_mode': 'form',
            'target': 'new',
        }
    
    def action_manual_search(self):
        """Manual search action - triggered by button click"""
        if not self.search_term or len(self.search_term) < 2:
            raise UserError("Please enter at least 2 characters to search.")
        
        # Clear previous results and selection
        self.search_results = False
        self.selected_product_id = False
        
        # Perform the search
        self._perform_search()
        
        # Return action to refresh the view
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'bulk.upload.product.search',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }
    
    def action_clear_search(self):
        """Clear search and reset filters"""
        self.search_term = False
        self.search_results = [(5, 0, 0)]  # Clear all search results
        self.selected_product_id = False
        self.category_id = False
        return True
    
    @api.onchange('search_term')
    def _onchange_search_term_clear(self):
        """Clear results when search term is cleared"""
        if not self.search_term:
            self.search_results = [(5, 0, 0)]
            self.selected_product_id = False
    
    def action_back_to_validate(self):
        """Go back to the validate files stage"""
        self.ensure_one()
        
        # Return to the main wizard instead of just closing
        # This ensures the main wizard stays open
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'bulk.upload.wizard',
            'res_id': self.wizard_id.id,
            'view_mode': 'form',
            'target': 'new',
        }
