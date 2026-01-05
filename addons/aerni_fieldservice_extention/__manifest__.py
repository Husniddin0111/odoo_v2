{
    'name': 'Aerni Field Service Extension',
    'version': '17.0.1.0.0',
    'category': 'Services/Field Service',
    'summary': """Enhance Odoo’s Field Service module with advanced scheduling, optimized work orders, 
     and improved field technician workflows.""",
    'description': """The Aerni Field Service Extension extends Odoo’s native Field Service module to provide a more 
     efficient and customizable field operations experience. It introduces enhanced work order management, smarter 
     scheduling rules, and seamless integration with core business modules such as Sales, Project, and Inventory.
     """,
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni.com",
    'maintainer': 'Aerni AG',
    'depends': ['base','base_db_anonymization','industry_fsm_report'],
    'data': [
        'report/worksheet_custom_report_templates.xml',
    ],
    'images': [],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': False,
}
