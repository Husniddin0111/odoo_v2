{
    'name': "CAD Import",
    'version': "1.0.1",
    'depends': ['base', 'product', 'mrp', 'stock'],
    'author': "Aerni AG",
    'description': "This app allows the import of files stemming from the Aerni CAD system. It creates products, product variants, and bill of materials (BOMs) based on the imported data.",
    'category': 'Manufacturing',
    'license': 'LGPL-3',
    'data': [
        'security/cad_import_security.xml',
        'security/ir.model.access.csv',
        'views/z_cad_import_views.xml',
        'views/bulk_upload_views.xml',
        'data/server_actions.xml',
        'views/menu_items.xml',
    ],
    'application': True,
    'installable': True,
}