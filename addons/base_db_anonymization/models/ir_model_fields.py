import ast
import logging
import random

from odoo import _, api, fields, models
from odoo.exceptions import AccessError

_logger = logging.getLogger(__name__)


class IrModelField(models.Model):
    _inherit = "ir.model.fields"

    anonymize_id = fields.Many2one("ir.model.fields.anonymize", compute="_compute_anonymize_id")

    def _compute_anonymize_id(self):
        anonymize_ids = self.env["ir.model.fields.anonymize"].search([])
        anonymize_map = {rec.field_id.id: rec.id for rec in anonymize_ids}
        for field in self:
            field.anonymize_id = anonymize_map.get(field.id, False)


class IrModelFieldAnonymize(models.Model):
    _name = "ir.model.fields.anonymize"
    _description = "Anonymization Configuration"

    active = fields.Boolean(default=True)
    name = fields.Char(related="field_id.name", readonly=True)
    model = fields.Char(related="field_id.model", readonly=True)
    model_id = fields.Many2one("ir.model", compute="_compute_model_id", store=True, readonly=False)
    field_id = fields.Many2one("ir.model.fields", copy=False, ondelete='cascade', required=True)
    field_type = fields.Selection(related="field_id.ttype", readonly=True)
    anonymize_strategy = fields.Selection(
        [
            ("xml_id", "XML ID"),
            ("value", "Value"),
            ("random", "Random"),
            ("clear", "Clear"),
        ],
        help="Anonymiztion strategy.\n"
             "- xml_id: Concat model name and database id.\n"
             "- value: Apply a fixed value to all records.\n"
             "- random: Generate random values.\n"
             "- clear: Set field to False/null.",
    )
    domain = fields.Char(required=True, default="[]")
    anonymize_value = fields.Char(default="Lorem Ipsum")
    anonymize_random_range = fields.Char(help="Format: start, stop (e.g., '1, 100')")
    output_new_value = fields.Boolean(string="Output to Server Log")
    is_anonymized = fields.Boolean()

    @api.depends("field_id")
    def _compute_model_id(self):
        for anon in self:
            anon.model_id = anon.field_id.model_id

    def action_anonymize_records(self):
        if not self.env.user.has_group("base_db_anonymization.can_anonymize_records"):
            raise AccessError(_("User is not allowed to anonymize records."))

        messages = []

        for anon in self.filtered(lambda a: not a.is_anonymized):
            try:
                domain = ast.literal_eval(anon.domain)
            except (ValueError, SyntaxError) as e:
                _logger.error(_("Invalid domain for field '%s': %s"), anon.name, e)
                continue

            records = self.env[anon.field_id.model].with_context(prefetch_fields=False).search(domain)
            fieldname = anon.field_id.name
            fieldtype = anon.field_id.ttype

            if not records:
                anon.write({"is_anonymized": True})
                continue

            _logger.warning("Anonymizing field '%s' on model '%s' for %d records.", anon.name, anon.model, len(records))

            if anon.anonymize_strategy == "xml_id":
                for rec in records:
                    new_value = f"{rec._name.replace('.', '_')}_{rec.id}"
                    if anon.output_new_value:
                        messages.append(f"{fieldname}: {getattr(rec, fieldname, '-')!r}  >>>  {new_value}")
                    rec.write({fieldname: new_value})

            elif anon.anonymize_strategy == "random":
                try:
                    range_vals = list(map(int, anon.anonymize_random_range.split(",")))
                    if len(range_vals) != 2:
                        raise ValueError
                    for rec in records:
                        new_value = random.randint(*range_vals)
                        if anon.output_new_value:
                            messages.append(f"{fieldname}: {getattr(rec, fieldname, '-')!r}  >>>  {new_value}")
                        rec.write({fieldname: new_value})
                except ValueError:
                    _logger.error("Invalid format for anonymize_random_range: '%s'. Use format like '1, 100'", anon.anonymize_random_range)
                    continue

            elif anon.anonymize_strategy == "value":
                try:
                    new_value = anon.anonymize_value
                    if fieldtype == "integer":
                        new_value = int(new_value)
                    elif fieldtype == "float":
                        new_value = float(new_value)
                    elif fieldtype == "boolean":
                        new_value = new_value.lower() in ("true", "1", "yes")

                    if anon.output_new_value:
                        messages.append(f"{fieldname}: ... >>> {new_value}")

                    records.write({fieldname: new_value})
                except Exception as e:
                    _logger.error("Could not convert 'anonymize_value' to correct type: %s", e)
                    continue

            elif anon.anonymize_strategy == "clear":
                records.write({fieldname: False})

            anon.write({"is_anonymized": True})

        if messages:
            _logger.warning("Anonymized values:\n%s", "\n".join(messages))