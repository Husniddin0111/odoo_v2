{
    'name': 'Aerni Mail Extension',
    'version': '17.0.1.0.0',
    'category': 'Productivity/Discuss',
    'summary': """Enhance Odoo’s mail features with advanced customization, improved notifications, and seamless 
     communication tools.""",
    'description': """The Aerni Mail Extension enhances Odoo’s native mail features by introducing improved email 
     template management, smarter notification handling, and seamless integration across core apps like Sales, Purchase,
     and etc. Designed to streamline communication, it allows businesses to customize mail behavior, reduce unnecessary 
     notifications, and maintain consistent, professional messaging. With its user-friendly enhancements, this module 
     helps teams save time, improve efficiency, and ensure clearer, more effective communication with both customers 
     and internal users.""",
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni.com",
    'maintainer': 'Aerni AG',
    'depends': ['base','base_db_anonymization','mail','sale','purchase'],
    'data': [
        'data/mail_templates_email_layouts.xml',
        'views/res_users_views.xml'
    ],
    'images': [],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': False,
}