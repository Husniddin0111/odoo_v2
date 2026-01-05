/** @odoo-module **/

import { NameAndSignature } from "@web/core/signature/name_and_signature";
import { patch } from "@web/core/utils/patch";
import { useState } from "@odoo/owl";

patch(NameAndSignature.prototype, {
    setup() {
        super.setup();
        this.state = useState({
            signMode:
            this.props.mode || "draw",  // default draw (never auto)
            showSignatureArea: !!(this.props.noInputName || this.defaultName),
            showFontList: false,
        });
    }
})
