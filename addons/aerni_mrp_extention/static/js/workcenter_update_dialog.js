/** @odoo-module */
import { Dialog } from "@web/core/dialog/dialog";
import { Component } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { FormController } from "@web/views/form/form_controller";
import { GanttController } from "@web_gantt/gantt_controller";
import { GanttModel } from "@web_gantt/gantt_model";

export class WorkcenterUpdateDialog extends Component {
    setup() {
        this.orm = useService("orm");
    }

    async onConfirm() {
        if (this.props.onConfirm) {
            await this.props.onConfirm(true);
        }
        this.props.close();
    }

    async onCancel() {
        if (this.props.onConfirm) {
            await this.props.onConfirm(false);
        }
        this.props.close();
    }

    static template = "aerni_mrp_extention.WorkcenterUpdateDialog";
}

WorkcenterUpdateDialog.components = { Dialog };
WorkcenterUpdateDialog.props = {
    close: Function,
    onConfirm: Function,
    size: { type: String, optional: true },
    title: { type: String, optional: true },
};

// === Helper function to check and handle workcenter changes === //
async function handleWorkcenterChange(recordId, newWorkcenterId, orm, dialogs, saveFn) {
    console.log("🔍 handleWorkcenterChange called", { recordId, newWorkcenterId });

    // 1️⃣ Read current (DB) workcenter
    const recordData = await orm.read("mrp.workorder", [recordId], ["workcenter_id"]);
    const dbWorkcenterId = recordData?.[0]?.workcenter_id?.[0];

    console.log("📊 DB Workcenter:", dbWorkcenterId, "New:", newWorkcenterId);

    // 2️⃣ If workcenter not changed, just save normally
    if (!newWorkcenterId || newWorkcenterId === dbWorkcenterId) {
        console.log("✅ No workcenter change, saving normally");
        await saveFn();
        return;
    }

    // 3️⃣ Ask backend if update is allowed for this new workcenter
    const shouldShowDialog = await orm.call(
        "mrp.workorder",
        "has_update_allowed_workcenter",
        [recordId, newWorkcenterId],
        {}
    );

    console.log("🔔 Should show dialog:", shouldShowDialog);

    // 4️⃣ If backend says not allowed → just save
    if (!shouldShowDialog) {
        console.log("✅ Dialog not needed, saving");
        await saveFn();
        return;
    }

    // 5️⃣ Otherwise show confirmation dialog
    console.log("🎯 Showing dialog");
    return new Promise((resolve) => {
        dialogs.add(WorkcenterUpdateDialog, {
            size: "md",
            title: "Workcenter Change Detected",
            onConfirm: async (applyToBOM) => {
                await saveFn();
                if (applyToBOM) {
                    await orm.call(
                        "mrp.workorder",
                        "action_update_bom_workcenter",
                        [recordId],
                        {}
                    );
                }
                resolve();
            },
        });
    });
}

// === Patch Form Controller === //
patch(FormController.prototype, {
    setup() {
        super.setup(...arguments);
        this.dialogs = useService("dialog");
        this.orm = useService("orm");
    },

    async save(params) {
        const resModel = this.model.root.resModel;

        if (resModel === "mrp.workorder") {
            console.log("💾 FormController.save() - mrp.workorder");
            const recordId = this.model.root.resId;
            const newWorkcenterId = this.model.root.data.workcenter_id?.[0];

            await handleWorkcenterChange(
                recordId,
                newWorkcenterId,
                this.orm,
                this.dialogs,
                async () => await super.save(params)
            );
            return;
        }

        await super.save(params);
    },
});

// === DEBUG: Patch ALL possible Gantt methods === //
patch(GanttController.prototype, {
    setup() {
        console.log("🎮 GanttController.setup() called");
        super.setup(...arguments);
        this.dialogs = useService("dialog");
        this.orm = useService("orm");
    },

    async onWillSaveRecord(...args) {
        console.log("🎮 GanttController.onWillSaveRecord()", args);
        return await super.onWillSaveRecord?.(...args);
    },

    async onDidSaveRecord(...args) {
        console.log("🎮 GanttController.onDidSaveRecord()", args);
        return await super.onDidSaveRecord?.(...args);
    },
});

patch(GanttModel.prototype, {
    setup() {
        console.log("📦 GanttModel.setup() called");
        super.setup(...arguments);
        this.dialogs = useService("dialog");
        this.ormService = useService("orm");
    },

    async reschedule(ids, schedule, isUTC) {
        console.log("📦 GanttModel.reschedule()", { ids, schedule, isUTC, resModel: this.metaData.resModel });

        if (this.metaData.resModel === "mrp.workorder" && schedule && schedule.workcenter_id) {
            const recordId = Array.isArray(ids) ? ids[0] : ids;
            const newWorkcenterId = schedule.workcenter_id;

            await handleWorkcenterChange(
                recordId,
                newWorkcenterId,
                this.ormService,
                this.dialogs,
                async () => await super.reschedule(ids, schedule, isUTC)
            );
            return;
        }

        return await super.reschedule(ids, schedule, isUTC);
    },

    async _writeRecord(id, data) {
        console.log("📦 GanttModel._writeRecord()", { id, data, resModel: this.metaData.resModel });

        if (this.metaData.resModel === "mrp.workorder" && data.workcenter_id) {
            const recordId = id;
            const newWorkcenterId = data.workcenter_id;

            await handleWorkcenterChange(
                recordId,
                newWorkcenterId,
                this.ormService,
                this.dialogs,
                async () => await super._writeRecord(id, data)
            );
            return;
        }

        return await super._writeRecord(id, data);
    },

    async update(id, data) {
        console.log("📦 GanttModel.update()", { id, data, resModel: this.metaData?.resModel });
        return await super.update?.(id, data);
    },
});