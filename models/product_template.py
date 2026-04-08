from odoo import models, fields, api
from odoo.exceptions import UserError
from datetime import datetime

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    manager_approved = fields.Boolean(string="Manager Approved", default=False)
    sale_line_warn_msg = fields.Selection([
        ('0', 'Focus'),
        ('1', 'Requires Approval'),
        ('2', 'Blocked')
    ], string='Warning Message', default='0', store=True)

    purchase_line_warn_msg = fields.Selection([
        ('0', 'Focus'),
        ('1', 'Requires Approval'),
        ('2', 'Blocked')
    ], string='Warning Message', default='0', store=True)

# class ProductProduct(models.Model):
#     _inherit = 'product.product'
#
#     manager_approved = fields.Boolean(string="Manager Approved", related='template_id.manager_approved')
#
#     sale_line_warn_msg = fields.Selection([
#         ('0', 'Focus'),
#         ('1', 'Requires Approval'),
#         ('2', 'Blocked')
#     ], string='Warning Message',related='template_id.sale_line_warn_msg')
