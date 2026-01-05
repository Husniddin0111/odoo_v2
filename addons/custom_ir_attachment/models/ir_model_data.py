from odoo import models, api


class AttachmentHelper(models.Model):
    _inherit = "product.template"

    @api.model
    def get_view_id_js(self, xmlid):
        record = self.env.ref(xmlid, raise_if_not_found=False)
        return record.id if record else False
