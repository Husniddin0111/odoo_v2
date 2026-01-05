{
    'name': "Product Attachments by Variant",
    'version': '1.0.0',
    'category': "Extra Tools",
    'author': 'Aerni AG',
    'website': 'https://www.aerni-waldkirch.ch/',
    'depends': ['base','product','purchase','sale'],
    'data': [
        'views/product_template_views.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'custom_ir_attachment/static/src/js/listrenderer_inherit.js',
            'custom_ir_attachment/static/src/scss/tags.scss',
        ],

    },
    'license': 'AGPL-3',
    'installable': True,
    'auto_install': False,
    'application': True,
}
