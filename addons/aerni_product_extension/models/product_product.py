from odoo import models

from odoo.exceptions import UserError
import datetime


class ProductProduct(models.Model):
    _inherit = "product.product"

    def action_unmanufacturable(self):
        if self.x_studio_pool_status == "Impossible":
            raise UserError("Wurde bereits als Nicht Herstellbar markiert.")
        if not self.x_manufacture_impossible_reason:
            raise UserError(
                "Es muss ein Grund angegeben werden, warum das Produkt von uns nicht hergestellt werden kann")
        self.write({'x_studio_pool_status': "Impossible"})
        self.product_tmpl_id.write({'description_sale': str(
            self.product_tmpl_id.description_sale) + "<br/>Dieser Artikel ist von uns leider <br/><strong>NICHT "
                                                     "HERSTELLBAR</strong>"})
        self.write({'route_ids': None})
        reason = self.x_manufacture_impossible_reason.x_name or ""
        comment = self.x_manufacture_impossible_comment or ""

        for line in self.x_studio_sale_order.order_line:
            if line.product_id.id == self.id:
                line_name = (
                        "Dieser Artikel ist von uns leider NICHT HERSTELLBAR"
                        + f"\nGrund: {reason}"
                        + (f"\nKommentar: {comment}")
                )
                line.write({'name': line_name, 'price_unit': 0})

        so_has_open_captures = 0
        for line in self.x_studio_sale_order.order_line:
            if (line.x_studio_poolbearbeitung == False or line.product_id.x_studio_pool_status == "Done" or
                    line.product_id.x_studio_pool_status == "Impossible" or line.product_id.categ_id.id == 82):
                a = 1
            else:
                so_has_open_captures = 1

        self.write({'x_studio_captured_by': self.env.user.id})
        self.write({'x_studio_captured_on': datetime.datetime.now()})
        self.message_post(body="Wurde in der Poolerfassung als Nicht Herstellbar markiert.")

        if so_has_open_captures == 0 and self.x_studio_sale_order:
            self.x_studio_sale_order.write({'x_studio_pool_status': "Bestellanfrage erstellen"})
            self.env['mail.activity'].create({
                'res_id': self.x_studio_sale_order.id,
                'res_model': "sale.order",
                'res_model_id': 286,
                'user_id': self.x_studio_sale_order.user_id.id,
                'note': "In der Poolbearbeitung wurden alle Produkte erfasst. Die Stücklisten können nun kontrolliert "
                        "werden und falls korrekt die Bestellanfragen ausgelöst.",
                'summary': "Bestellanfrage kann erstellt werden",
                'activity_type_id': 11,
            })
