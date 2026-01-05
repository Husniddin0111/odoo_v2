# -*- coding: utf-8 -*-
{
    'name': 'FA Workshop Reports',
    'version': '17.0.1.0.0',
    'category': 'Manufacturing',
    'summary': 'Optimized FA Workshop and CNC Production Order Reports',
    'description': """
        Enhanced production order reports for workshop and CNC operations:
        * Optimized FA Workshop report with target times per work order
        * BOM components display with drawing numbers and article codes
        * Product information text field for requirements and assistance
        * Mandatory work steps with individual adaptability
        * One-page layout optimization
        * Comments and notes repositioned above inspection sections
    """,
    'author': 'Aerni AG',
    'website': 'https://www.aerni-waldkirch.ch',
    'depends': [
        'base',
        'web',
        'mrp',
        'product',
        'purchase',
        'stock',
    ],
    'data': [
        'data/report_actions.xml',
        'report/fertigungsauftrag_w.xml',
        'report/fertigungsauftrag_c.xml',
    ],
    'demo': [],
    'installable': True,
    'auto_install': False,
    'application': False,
    'license': 'LGPL-3',
}
