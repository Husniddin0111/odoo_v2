{
    'name': 'Aerni Product Extension',
    'version': '17.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': """Enhance Odoo’s Product Management with advanced customization, automation, and seamless integration 
    for Aerni’s business processes.""",
    'description': """The Aerni Product Extension module enhances Odoo’s standard product management by introducing 
    advanced configuration options, additional product fields, and seamless integration with key business modules such 
    as Sales, Purchase, and Manufacturing. It is designed to optimize product data handling, improve traceability, and 
    support Aerni-specific workflows, ensuring consistency and efficiency across all related operations while 
    maintaining compatibility with Odoo’s core functionality.""",
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni-waldkirch.ch",
    'maintainer': 'Aerni AG',
    'depends': ['base','base_db_anonymization','sale'],
    'data': [
        'views/product_product_views.xml'
    ],
    'images': [],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': False,
}
