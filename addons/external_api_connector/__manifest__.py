# -*- coding: utf-8 -*-

{
    'name': 'External API Connector',
    'version': '1.0',
    'author': 'Aerni AG',
    'category': 'Tools',
    'summary': 'Stellt die Verbindung zu externen API her',
    'description': """
Dieses Modul stellt die Verbindung zu einer externen API her und ermöglicht den Datentransfer zwischen Odoo und den externen Diensten.
    """,
    'license': 'LGPL-3',
    'depends': ['base','base_automation', 'mail'],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'views/server_actions.xml',
    ],
    'application': True,
    'installable': True,
    'auto_install': False,
}