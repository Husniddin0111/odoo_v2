{
    'name': 'Aerni Website Extension',
    'version': '17.0.1.0.0',
    'category': 'Website',
    'summary': """Enhance your Odoo website with advanced customization options and extended functionality for a 
     smoother user experience.""",
    'description': """The Aerni Website Extension module extends Odoo’s website functionalities by providing additional 
     tools and features that make your website more flexible, customizable, and user-friendly. It is designed to 
     simplify website management while offering more control over design, navigation, and content.With this extension,
     you can tailor the website to meet specific business needs. It improves usability for visitors and provides 
     administrators with enhanced options to manage pages, layouts, and interactive elements without heavy 
     customization.The module is lightweight, easy to install, and fully compatible with Odoo’s native Website and 
     eCommerce applications. Whether you are looking to streamline workflows, improve customer engagement, or add new 
     website features, Aerni Website Extension helps you achieve that effortlessly.It is ideal for businesses that need 
     extra flexibility in their Odoo website setup while maintaining compatibility with core Odoo updates.
     """,
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni.com",
    'maintainer': 'Aerni AG',
    'depends': ['base','base_db_anonymization','web', 'industry_fsm'],
    'data': [],
    'assets': {
    'web.assets_frontend': [
        'aerni_website_extention/static/src/xml/name_and_signature.xml',
        'aerni_website_extention/static/src/js/name_and_signature.js'
     ]},
    'images': [],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': False,
}
