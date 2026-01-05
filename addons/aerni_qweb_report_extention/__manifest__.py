{
    'name': 'Aerni Qweb Report Extention',
    'version': '17.0.1.0.0',
    'category': 'Sales/Sales',
    'summary': """Centralized module for customizing and enhancing Qweb reports for Sale Orders and Invoices in Odoo.""",
    'description': """
        This module inherits and customizes the Qweb reports for Sale Orders and Customer Invoices in Odoo 17.
    """,
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni-waldkirch.ch",
    'maintainer': 'Aerni AG',
    'depends': ['base', 'sale', 'account'],
    'data': [
        "views/invoice_report_template.xml",
        "views/saleorder_report_template.xml"
    ],
    'images': [],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': False,
}
