{
    'name': 'Aerni Sale Extension',
    'version': '17.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': """Centralized extension module for all customizations related to the Odoo Sale app.""",
        'description': """This module is designed to centralize and organize all customizations 
        and enhancements made to the standard Odoo Sale app. Instead of scattering changes across multiple modules,
        this module provides a structured approach to extending core sale functionalities. It can include custom fields, 
        modified views, automation logic, workflow improvements, access rules, and integrations specific to project 
        management needs. By collecting all related changes in one place, the module ensures better maintainability, avoids 
        duplication, and keeps the overall system architecture clean and scalable.
    """,
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni.com",
    'maintainer': 'Aerni AG',
    'depends': ['base','base_db_anonymization','sale_management','purchase'],
    'data': [
        'data/ir_actions_server_data.xml',
        'views/sale_order_template.xml',
        'views/sale_order_views.xml',
        'views/purchase_order_views.xml'
    ],
    'images': [],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': False,
}
