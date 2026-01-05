/** @odoo-module **/

import { X2ManyField } from "@web/views/fields/x2many/x2many_field";
import { patch } from "@web/core/utils/patch";
import { makeContext } from "@web/core/context";

patch(X2ManyField.prototype, {
    async onAdd({ context, editable } = {}) {
        if (this.props.name === "variant_attachment_ids") {
            const parentRecord = this.props.record;

            // Ensure parent record exists
            if (!parentRecord.resId) {
                await parentRecord.save();
            }

            const templateId = Array.isArray(parentRecord.data.product_tmpl_id)
                ? parentRecord.data.product_tmpl_id[0]
                : parentRecord.data.product_tmpl_id;

            context = makeContext([
                this.props.context,
                context,
                {
                    default_x_product_template: templateId,
                    default_variant_ids: parentRecord.resId ? [[6, 0, [parentRecord.resId]]] : undefined,
                    default_res_model: false,
                    default_res_id: false,
                },
            ]);

            // Resolve the XML ID to a real view ID
            const viewId = await this.env.services.orm.call(
                "product.template",
                "get_view_id_js",
                ["custom_ir_attachment.view_new_form_attachments"]
            );

            // Open wizard and fetch result once it closes
            const newAttachmentId = await new Promise((resolve) => {
                this.env.services.action.doAction(
                    {
                        type: "ir.actions.act_window",
                        res_model: "ir.attachment",
                        views: [[viewId, "form"]],
                        target: "new",
                        context: context,
                    },
                    {
                        onClose: async () => {
                            // Explicitly fetch the latest attachment created by this wizard
                            const attachment = await this.env.services.orm.call(
                                "ir.attachment",
                                "search_read",
                                [[["x_product_template", "=", templateId]]],
                                { fields: ["id"], order: "id desc", limit: 1 }
                            );
                            resolve(attachment.length ? attachment[0].id : undefined);
                        },
                    }
                );
            });
            if (newAttachmentId) {
                await parentRecord.load();
            }
            return;
        }
        return super.onAdd({ context, editable });
    },
});
