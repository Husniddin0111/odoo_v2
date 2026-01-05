{
    'name': 'Aerni Helpdesk Extension',
    'version': '17.0.1.0.0',
    'category': 'Services/Helpdesk',
    'summary': """Enhance Odoo’s Helpdesk module with advanced automation, improved ticket visibility, and streamlined 
    customer support workflows.""",
    'description': """The Aerni Helpdesk Extension extends Odoo’s native Helpdesk features to provide a more efficient 
    and customizable support experience.It introduces enhanced ticket management tools, smarter automation rules, and 
    better integration with core business modules such as Sales, Project, and CRM.With features designed to simplify 
    agent workflows and improve response times, this extension helps support teams manage tickets more effectively, 
    prioritize customer issues, and maintain high service standards.Key highlights include improved ticket assignment 
    logic, customizable SLA tracking, and refined customer communication tools.Ideal for organizations looking to 
    deliver faster, more transparent, and more professional customer support.""",
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni-waldkirch.ch",
    'maintainer': 'Aerni AG',
    'depends': ['base','base_db_anonymization','helpdesk'],
    'data': [
        'data/ir_cron.xml',
        'views/roles_views.xml',
        'views/helpdesk_kanban_view.xml'
    ],
    'images': [],
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': False,
}
