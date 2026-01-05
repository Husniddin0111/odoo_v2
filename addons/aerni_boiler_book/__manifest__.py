{
    "name": "Aerni Boiler Book",
    "description": "",
    "version": "17.0.1.0.0",
    "depends": ["base", 'mail', 'mrp', 'helpdesk', 'product', 'project', 'sale', 'documents',
                'purchase', 'base_automation'],
    "data": [
        "security/boiler_security_group.xml",
        "views/x_server_actions.xml",
        'views/automation_rules.xml',
        "views/x_bb_chapter.xml",
        "views/x_bb_component.xml",
        "views/x_bb_component_main.xml",
        "views/x_bb_doctype.xml",
        "views/x_bb_document.xml",
        "views/x_boiler_book_bb.xml",
        "views/boiler_book_menus.xml",
        "views/x_boiler_report_template.xml",

    ],
    "pre_init_hook": "pre_init_hook",  # 👈 add this line
    "installable": True,
    "application": True,

}
