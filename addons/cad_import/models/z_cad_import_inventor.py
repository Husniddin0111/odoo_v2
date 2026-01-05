from odoo import models, fields, api
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class ZCadImportInventor(models.Model):
    _name = "z_cad_import_inventor"
    _description = "CAD Import from Inventor"

    z_description = fields.Char(string="Beschreibung") #beschreibung
    z_drawing_number = fields.Char(string="Bauteilnummer") #bauteilnummer
    z_quantity = fields.Float(string="Anzahl") #anzahl
    z_object = fields.Char(string="Objekt") #objekt
    z_odoo_default_code = fields.Char(string="Odoo-Artikelnummer") #odoo_artikelnummer
    z_com_tag = fields.Char(string="Kommissionstag") #kommissionstag

    @api.model_create_multi
    def create(self, vals_list):
        """Create records and automatically transfer to processing (batch-compatible)"""
        records = super().create(vals_list)
        # Automatically transfer to processing
        records.transfer_to_processing()
        return records

    def transfer_to_processing(self):
        """Transfer records from inventor import to processing model"""
        for record in self:
            # Create record in processing model
            self.env['z_cad_import_processing'].create({
                'z_description': record.z_description,
                'z_drawing_number': record.z_drawing_number,
                'z_quantity': record.z_quantity,
                'z_object': record.z_object,
                'z_odoo_default_code': record.z_odoo_default_code,
                'z_com_tag': record.z_com_tag,
            })
            
        # Delete processed records from inventor model
        self.unlink()
        
        return True
