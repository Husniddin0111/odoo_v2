from odoo import models, fields

class ProductProduct(models.Model):
    _inherit = 'product.product'
    
    z_cad_import_object = fields.Char(string="CAD Import Objekt", help="Stücklisten Level aus cad_import")
    x_variant_seller_ids_variant = fields.One2many(
        'product.supplierinfo', 
        'product_id', 
        string="Variant Suppliers",
        help="Supplier information specific to this product variant"
    )