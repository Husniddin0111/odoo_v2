from odoo import api, models, fields


class SaleOrder(models.Model):
    """
    Inherits the Sale Order model to extend functionality for synchronizing
    product-related text into order lines and sale order options.

    Features added:
        - Automatically updates line descriptions with product display name,
          sales description, and custom variable text (`x_var_text`).
        - Refreshes order line and option texts when the sale order template changes.
    """
    _inherit = "sale.order"

    is_apply_discount_all_lines = fields.Boolean(string="Rabatt für alle Zeilen anwenden")




    def update_text(self, line):
        """
        Update the description (name) of a sale order line or sale order option
        with details from the related product.

        The method builds the line's description in the following order:
        1. Product display name
        2. Product sales description (if available)
        3. Product custom variable text (if available)

        Args:
            line (recordset): A sale order line or sale order option record.
        """
        name = line.product_id.display_name
        if line.product_id.description_sale:
            if name:
                name += "\n"
            name += line.product_id.description_sale
        if line.product_id.x_var_text:
            if line.product_id.description_sale:
                name += "\n"
            name += line.product_id.x_var_text
        if name:
            if line.name != name:
                line.write({'name': name})

    def action_sale_text_from_product(self):
        """
        Update the text of all sale order lines and option lines
        for the current sale orders, based on their related products.

        Iterates through:
            - Order lines (`order_line`)
            - Sale order options (`sale_order_option_ids`)
        and applies `update_text` to each line.
        """
        for record in self:
            for line in record.order_line:
                record.update_text(line)

            for line in record.sale_order_option_ids:
                record.update_text(line)

    def write(self, vals):
        """
        Override of the write method to update sale order lines and options
        when the sale order template is changed.

        If `sale_order_template_id` is updated, the method triggers
        `action_sale_text_from_product` to refresh the text of lines
        with the product descriptions.

        Args:
            vals (dict): Dictionary of field values to be updated.

        Returns:
            recordset: Result of the super call to `write`.
        """
        res = super().write(vals)
        if "sale_order_template_id" in vals:
            self.action_sale_text_from_product()
        return res
