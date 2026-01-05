{
    'name': 'Aerni Manufacturing Extension',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing/Manufacturing',
    'summary': """Centralized customizations and enhancements for the Odoo Manufacturing module.""",
    'description': """This module provides a structured and centralized extension for the Odoo Manufacturing (MRP) app. 
     It brings together all custom fields, adjusted views, automation logic, workflow improvements, and reporting 
     enhancements into one place.By consolidating changes into a single module, it ensures better maintainability, 
     avoids duplication, and keeps the system architecture clean and scalable. This makes it easier to manage production
     workflows, implement company-specific manufacturing rules, and adapt Odoo’s manufacturing features to Aerni AG’s 
     business processes.""",
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni-waldkirch.ch",
    'maintainer': 'Aerni AG',
    'depends': ['base', 'base_db_anonymization', 'mrp_workorder', 'mrp', 'account', 'analytic'],
    'data': [
        'views/mrp_workorder_views.xml',
        'views/mrp_production_views.xml',
        'views/account_analytic_view.xml'
    ],
    'assets': {
        'web.assets_backend': [
            'aerni_mrp_extention/static/src/js/workcenter_update_dialog.js',
            'aerni_mrp_extention/static/src/xml/workcenter_update_dialog.xml',
        ],
    },
    'images': [],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': False,
}
