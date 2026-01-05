{
    'name': 'Aerni Account Move',
    'version': '17.0.1.0.0',
    'category': 'Accounting/Accounting',
    'summary': """Tax validation for customer invoices""",
    'description': """This module adds validation logic to customer invoices:
        - Ensures all invoice lines (excluding notes and sections) have taxes configured
        - Raises an error if taxes are missing
        - Creates an activity if tax rate contains "7.7%" for review
    """,
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni-waldkirch.ch",
    'maintainer': 'Aerni AG',
    'depends': ['base', 'account'],
    'data': [],
    'images': [],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': True,
    'application': False,
}
