{
    'name': 'Capture Sale Products & Project Tasks',
    'version': '17.0.1.0.2',
    'summary': 'Capture product data from documents + extended attachment management for project tasks',
    'description': """
This combined module allows you to:
    - Upload and process documents in Parseur
    - Retrieve extracted data via the Parseur API
    - Convert positions into product records
    - Track the status of document processing

Additionally, it extends project tasks by:
    - Adding a dedicated “Attachments” field to project tasks
    - Categorizing attachments by type (inquiry, drawing, specifications)
    - Providing a separate page in the task form view for attachment management
    - Automatically updating the task description when new email messages arrive
    """,
    'category': 'Sales/Project',
    'author': 'Aerni AG',
    'company': 'Aerni AG',
    'website': "https://www.aerni-waldkirch.ch/",
    'license': 'LGPL-3',
    'depends': [
        'base',
        'sale',
        'project',
        'mrp',
        'mail',
    ],
    'data': [
        'security/groups.xml',
        'security/ir.model.access.csv',

        'views/capture_product_views.xml',
        'views/capture_product_items_views.xml',
        'views/capture_product_items_actions.xml',

        'views/project_task_views.xml',
        'views/capture_manufacture_step_tree.xml',
        'views/capture_product_actions_views.xml',
        'views/project_task_views_inherit.xml',
    ],
    'demo': [],
    'installable': True,
    'application': True,
    'auto_install': False,
}
