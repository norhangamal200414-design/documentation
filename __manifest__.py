{
    'name': 'Product Warning',
    'category': 'Sales',
    'summary': 'Control product sales with warning levels',
    'description': 'Manage product warnings: normal, requires approval, blocked.',
    'depends': ['base', 'product', 'sale', 'mail'],
    'data': [
        'security/sales_approval_group.xml',
        'security/purchase_approval_group.xml',
        'views/product_template_views.xml',
        'views/sales_order_line.xml',
        'views/purchase_order_line.xml'

    ],
    'installable': True,
    'application': False,
}
