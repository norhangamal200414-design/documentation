from odoo import models, fields, api
from odoo.exceptions import UserError
from datetime import datetime

class PurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    purchase_line_warn_msg = fields.Selection(
        related='product_id.purchase_line_warn_msg',
        string='Warning Message',
        readonly=True,
        store=True
    )
    approval_status = fields.Selection([
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected')
    ], string='Approval Status', default='pending')

    def create(self, vals):
        line = super().create(vals)
        line.order_id._check_lines_warning()
        return line

    def write(self, vals):
        res = super().write(vals)
        self.order_id._check_lines_warning()
        return res

    def action_approve(self):
        for line in self:
            line.approval_status = 'approved'
            order = line.order_id
            # إذا كل الخطوط تحققت
            if all(l.approval_status == 'approved' or l.purchase_line_warn_msg == '0' for l in order.order_line):
                order.manager_approved = True
                order.approval_state = 'approved'
                order.message_post(body="Manager approved all high-warning products.")
            # # حذف أي Activity
            # self.env['mail.activity'].search([
            #     ('res_id', '=', order.id),
            #     ('res_model_id', '=', self.env['ir.model']._get('purchase.order').id)
            # ]).unlink()

    def action_reject(self):
        for line in self:
            line.approval_status = 'rejected'
            order = line.order_id
            order.manager_approved = False
            order.approval_state = 'rejected'
            # حذف الخطوط المرفوضة إذا لازم
            # self.unlink()  # اختياري
            self.env['mail.activity'].search([
                ('res_id', '=', order.id),
                ('res_model_id', '=', self.env['ir.model']._get('purchase.order').id)
            ]).unlink()
            order.message_post(body=f"Manager rejected product {line.product_id.name}.")

class PurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    manager_approved = fields.Boolean(default=False)
    approval_state = fields.Selection([
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], string="Approval State", default='pending')

    @api.model
    def create(self,vals):
        res = super().create(vals)
        for order in res:
            for line in order.order_line:
                res.env['mail.activity'].create({
                    'res_model_id': self.env['ir.model']._get_id('purchase.order'),
                    'res_id': res.id,
                    'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                    'summary': ('Check Product'),
                    'note': "test",
                    'user_id': res.env.user.id,
                    'date_deadline': datetime.now(),
                })
        return res

    def _check_lines_warning(self):
        for order in self:
            # جلب كل مدراء المجموعة
            managers = self.env.ref('product_warning.group_purchase_approval_manager').users

            # خطوط فيها تحذير عالي
            high_warn_lines = order.order_line.filtered(lambda l: l.product_id.purchase_line_warn_msg in ['1', '2'])

            if high_warn_lines:
                for line in high_warn_lines:
                    product = line.product_id
                    # for manager in managers:
                    #     self.env['mail.activity'].create({
                    #         'res_model_id': self.env['ir.model']._get_id('purchase.order'),
                    #         'res_id': order.id,
                    #         'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                    #         'summary': "Product Approval Required",
                    #         'note': f"{product.name} was added in order {order.name} and requires your approval.",
                    #         'user_id': manager.id,  # إشعار يروح للمدير
                    #     })

                order.approval_state = 'pending'
                order.manager_approved = False
            else:
                order.approval_state = 'approved'
                order.manager_approved = True

    def _create_activity(self, order, manager_user, summary, note):
        existing_activity = self.env['mail.activity'].search([
            ('res_id', '=', order.id),
            ('res_model_id', '=', self.env['ir.model']._get('purchase.order').id),
            ('user_id', '=', manager_user.id),
            ('summary', '=', summary)
        ])
        if not existing_activity:
            self.env['mail.activity'].create({
                'res_id': order.id,
                'res_model_id': self.env['ir.model']._get('purchase.order').id,
                'activity_type_id': self.env.ref('mail.mail_activity_data_todo').id,
                'summary': summary,
                'note': note,
                'user_id': manager_user.id,
                'automated': False,
            })

    def button_confirm(self):
        manager_group = self.env.ref('product_warning.group_sales_approval_manager')

        for order in self:

            # --- لو المستخدم مدير: يسمح له بالتأكيد مباشرة ---
            if self.env.user in manager_group.users:
                return super(PurchaseOrder, self).button_confirm()

            # --- المستخدمين العاديين: يطبق عليهم شرط الموافقة ---
            products = order.order_line.mapped('product_id')
            need_approval = products.filtered(
                lambda p: p.purchase_line_warn_msg in ['1', '2'] and not order.manager_approved
            )

            if need_approval:
                raise UserError("Some products require manager approval before confirming.")

        return super(PurchaseOrder, self).button_confirm()