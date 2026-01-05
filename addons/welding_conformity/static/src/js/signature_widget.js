/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, onMounted, useRef } from "@odoo/owl";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class SignatureWidget extends Component {
    setup() {
        this.canvasRef = useRef("signature_canvas");
        this.isDrawing = false;
        
        onMounted(() => {
            this.setupCanvas();
        });
    }
    
    setupCanvas() {
        const canvas = this.canvasRef.el;
        const ctx = canvas.getContext('2d');
        
        // Set canvas size
        canvas.width = 400;
        canvas.height = 200;
        
        // Set drawing styles
        ctx.strokeStyle = '#000';
        ctx.lineWidth = 2;
        ctx.lineCap = 'round';
        
        // Clear canvas with white background
        ctx.fillStyle = '#fff';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        
        // Add event listeners
        canvas.addEventListener('mousedown', this.startDrawing.bind(this));
        canvas.addEventListener('mousemove', this.draw.bind(this));
        canvas.addEventListener('mouseup', this.stopDrawing.bind(this));
        canvas.addEventListener('mouseout', this.stopDrawing.bind(this));
        
        // Touch events for mobile
        canvas.addEventListener('touchstart', this.handleTouch.bind(this));
        canvas.addEventListener('touchmove', this.handleTouch.bind(this));
        canvas.addEventListener('touchend', this.stopDrawing.bind(this));
    }
    
    startDrawing(e) {
        this.isDrawing = true;
        const rect = this.canvasRef.el.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        
        const ctx = this.canvasRef.el.getContext('2d');
        ctx.beginPath();
        ctx.moveTo(x, y);
    }
    
    draw(e) {
        if (!this.isDrawing) return;
        
        const rect = this.canvasRef.el.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;
        
        const ctx = this.canvasRef.el.getContext('2d');
        ctx.lineTo(x, y);
        ctx.stroke();
    }
    
    stopDrawing() {
        this.isDrawing = false;
    }
    
    handleTouch(e) {
        e.preventDefault();
        const touch = e.touches[0];
        const mouseEvent = new MouseEvent(e.type === 'touchstart' ? 'mousedown' : 
                                        e.type === 'touchmove' ? 'mousemove' : 'mouseup', {
            clientX: touch.clientX,
            clientY: touch.clientY
        });
        this.canvasRef.el.dispatchEvent(mouseEvent);
    }
    
    clearSignature() {
        const canvas = this.canvasRef.el;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#fff';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
    }
    
    saveSignature() {
        const canvas = this.canvasRef.el;
        const dataURL = canvas.toDataURL('image/png');
        const base64Data = dataURL.split(',')[1];
        
        // Update the signature field and trigger signing
        this.props.record.update({ z_signature: base64Data });
        
        // Call the action_sign method
        this.props.record.save().then(() => {
            this.env.services.action.doActionButton({
                type: 'object',
                name: 'action_sign',
                resModel: this.props.record.resModel,
                resId: this.props.record.resId,
                context: this.props.record.context,
            });
        });
    }
}

SignatureWidget.template = "welding_conformity.SignatureWidget";
SignatureWidget.props = {
    ...standardFieldProps,
};

registry.category("fields").add("signature_widget", SignatureWidget);