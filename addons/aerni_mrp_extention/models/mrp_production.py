from odoo import models, fields
from datetime import date, timedelta


class MrpProduction(models.Model):
    _inherit = "mrp.production"

    material_delivery = fields.Html(
        string="Material Delivery",
        compute="_compute_material_delivery",
        sanitize=False,
        store=False,
        readonly=True
    )

    def _compute_material_delivery(self):
        today = date.today()
        for production in self:
            purchases = self.env['x_purchase'].search([
                ('x_mrp_production', '=', production.id),
                ('x_sourcing', '=', 'inventory'),
                ('x_product_category', 'not ilike', 'Produkterfassung'),
                ('x_product_category', 'not ilike', 'Montagematerial'),
            ])

            all_dates = []
            not_available = False
            suffix = ""

            for line in purchases.mapped('x_purchase_order_lines'):
                po_date = line.date_planned
                picking_dates = [
                    d for d in line.order_id.picking_ids.mapped('x_studio_lieferdatum_vereinbart') if d
                ]

                if not po_date and not picking_dates:
                    not_available = True
                    break

                if po_date:
                    all_dates.append(po_date)
                all_dates.extend(picking_dates)

            if not_available or not all_dates:
                production.material_delivery = "<span style='color:gray;font-weight:bold;'>Not Available</span>"
                continue

            latest_date = max(all_dates)
            base_str = f"erw. {latest_date.strftime('%d.%m.%y')}"

            # --- Append suffix with colors ---
            for pur in purchases:
                if pur.x_comm_tag_done_at:
                    suffix = " <span style='color:green;font-weight:bold;'>LE</span>"
                elif pur.x_delivery_date_plan and pur.x_delivery_date_plan <= (today - timedelta(days=3)):
                    suffix = " <span style='color:red;font-weight:bold;'>LE!</span>"
                else:
                    suffix = " <span style='color:orange;font-weight:bold;'>LE</span>"
                break  # first valid purchase only

            production.material_delivery = base_str + suffix
