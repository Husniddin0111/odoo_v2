# -*- coding: utf-8 -*-
{
    'name': 'Welding Conformity',
    # Bumped version to force module upgrade so the WPS report action gets (re)loaded
    'version': '17.0.1.0.33',
    'category': 'Manufacturing',
    'summary': 'Welding Quality Management and Conformity Tracking',
    'description': """
        Comprehensive welding quality management system including:
        * Feasibility analysis for welding projects
        * Welding procedure specifications (WPS)
        * Welder certifications and qualifications
        * Material and procedure tracking
        * Compliance with welding standards and norms
    """,
    'author': 'Aerni AG',
    'website': 'https://www.aerni-waldkirch.ch',
    'depends': [
        'base',
        'web',
        'sale',
        'mrp',
        'product',
        'hr',
        'account',
        'mail',
    ],
    'data': [
        # Security
        'security/welding_security.xml',
        'security/ir.model.access.csv',
        
        # Sequences
        'data/welding_sequences.xml',
        
    # Reports (actions and templates)
    'report/welding_wps_report.xml',
        'report/welding_feasibility_report.xml',
        'data/welding_procedure_data.xml',
        'data/welding_joint_type_data.xml',
        'data/welding_material_filler_data.xml',
        'data/welding_feasibility_group_data.xml',
        'data/welding_product_form_data.xml',
        'data/welding_norm_data.xml',
        'data/welding_inspection_classification_data.xml',
        'data/welding_construction_type_data.xml',
        'data/welding_joint_quality_data.xml',
        'data/welding_quality_level_iso5817_data.xml',
        'data/welding_ped_category_data.xml',
        'data/welding_feasibility_template_data.xml',
        'data/welding_position_iso6947_data.xml',
        'data/weld_execution_type_data.xml',
        
        # Views
        'views/product_views.xml',
        'views/welding_feasibility_views.xml',
        'views/welding_procedure_specification_views.xml',
        'views/welding_procedure_qualification_views.xml',
        'views/welding_certificate_views.xml',
        'views/welding_material_views.xml',
        'views/welding_joint_views.xml',
        'views/welding_joint_preparation_views.xml',
        'views/welding_classification_views.xml',
        'views/welding_norm_views.xml',
        'views/welding_norm_classification_views.xml',
    'views/welding_technical_views.xml',
        'views/user_signature_views.xml',
        
        # Menu
        'views/welding_menu.xml',
    ],
    'demo': [],
    'installable': True,
    'auto_install': False,
    'application': True,
    'license': 'LGPL-3',
}
