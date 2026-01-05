{
    'name': 'Aerni Project Extension',
    'version': '17.0.1.0.0',
    'category': 'Services/Project',
    'summary': """Centralized extension module for all customizations related to the Odoo Project app.""",
    'description': """This module is designed to centralize and organize all customizations 
    and enhancements made to the standard Odoo Project app. Instead of scattering changes across multiple modules,
    this module provides a structured approach to extending core project functionalities. It can include custom fields, 
    modified views, automation logic, workflow improvements, access rules, and integrations specific to project 
    management needs. By collecting all related changes in one place, the module ensures better maintainability, avoids 
    duplication, and keeps the overall system architecture clean and scalable.
    """,
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni.com",
    'maintainer': 'Aerni AG',
    'depends': ['base','base_db_anonymization','project','industry_fsm_sale'],
    'data': [
        'views/project_task_views.xml',
        'views/project_project_views.xml',
    ],
    'images': [],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': False,
}
