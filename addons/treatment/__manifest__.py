{
    'name': "Bearbeitungsschritte",
    'version': "1.0.0",
    'depends': ['base', 'mail'],
    'author': "Aerni AG",
    'description': "Treatment Steps Management - Migrated from Odoo Studio",
    'category': 'Manufacturing',
    'license': 'LGPL-3',
    'data': [
        'views/treatment_views.xml',
        'views/menu_items.xml',
    ],
    'application': True,
    'installable': True,
    'auto_install': False,
    'web_icon': 'treatment,static/description/icon.png',
}
