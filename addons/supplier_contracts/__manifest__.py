{
    'name': "Lieferantenverträge",
    'version': "1.0.0",
    'depends': ['base', 'mail'],
    'author': "Aerni AG",
    'description': "Verträge & Bewilligungen",
    'category': 'Sales',
    'license': 'LGPL-3',
    'data': [
        'views/supplier_contract_views.xml',
        'views/menu_items.xml',
    ],
    'application': True,
    'installable': True,
    'auto_install': False,
    'web_icon': 'supplier_contracts,static/description/icon.png',
}
