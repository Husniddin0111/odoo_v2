import datetime
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
import logging

_logger = logging.getLogger(__name__)


class XBBBoilerBook(models.Model):
    _name = 'x_boiler_book_bb'
    _description = 'Kesselbuch'
    _inherit = ['mail.thread', 'mail.activity.mixin']  # Add these
    _order = 'create_date desc'
    _rec_name = 'x_name'

    # Boolean field
    x_active = fields.Boolean(
        string='Aktiv',
        default=True,
        tracking=5,
    )

    # Selection fields
    x_72_hour_operation = fields.Selection(
        [('yes', 'Ja'), ('no', 'Nein')],
        string='72-h Betrieb ',
        tracking=True,
    )
    x_monitoring_interval = fields.Selection(
        selection=[('72h', 'Alle 72 Stunden'), ('24h', 'Alle 24 Stunden')],
        string='Überwachung / Kontrolle',
        tracking=True,
        help='Field created based on user data'
    )
    x_boiler_monitoring_type = fields.Selection(
        [('limited_supervision_24', 'Eingeschränkte Beaufsichtigung >24 Std.'),
         ('supervision_every_24', 'Eingeschränkte Beaufsichtigung alle 24 Std.')],
        string='Kesselausführung ',
        tracking=True,
    )
    x_boiler_type = fields.Selection(
        [('dk', 'Schnelldampferzeuger (Durchlaufkessel)')],
        string='Bauart ',
        tracking=True,
    )
    x_category_pressure_equipment = fields.Selection(
        [('category_1', 'Kategorie I'),
         ('category_2', 'Kategorie II'),
         ('category_3', 'Kategorie III'),
         ('category_4', 'Kategorie IV')],
        string='Kategorie Druckgeräter. ',
        tracking=True,
    )
    x_certification = fields.Selection(
        [('tuev', 'TÜV')],
        string='Abnahme ',
        tracking=True,
    )
    x_combustion_system = fields.Selection(
        [('gas', 'Gas'), ('oil', 'Öl'), ('dual-fuel', 'Zweistoff')],
        string='Feuerungsanlage ',
        tracking=True,
    )
    x_control_panel = fields.Selection(
        [('logo', 'Logo'), ('wago', 'Wago')],
        string='Steuerungsart ',
        tracking=True,
    )
    x_dosing_pump = fields.Selection(
        [('yes', 'Ja'), ('no', 'Nein')],
        string='Dosierpumpe ',
        tracking=True,
    )
    x_has_auto_start = fields.Selection(
        [('yes', 'Ja'), ('no', 'Nein')],
        string='Automatikstart ',
        tracking=True,
    )
    x_heat_exchanger = fields.Selection(
        [('with', 'mit Abgaswärmetauscher'), ('without', 'ohne Abgaswärmetauscher')],
        string='Abgaswärmetauscher ',
        tracking=True,
    )
    x_installation_type = fields.Selection(
        [('lying', 'Liegend'), ('standing', 'Stehend')],
        string='Bauausführung ',
        tracking=True,
    )
    x_steam_pressure_control = fields.Selection(
        [('modulating', 'Modulierend'), ('two-stage', 'Zweistufig')],
        string='Dampfdruckregelung ',
        tracking=True,
    )
    x_testkit_polyamin = fields.Selection(
        [('yes', 'Ja'), ('no', 'Nein')],
        string='Testkit Polyamin ',
        tracking=True,
    )
    x_water_softening_system = fields.Selection(
        selection=[('yes', 'Ja'), ('no', 'Nein')],
        string='Enthärtungsanlage',
        tracking=True,
        help='Field created based on user data'
    )

    # Many2one fields
    x_boiler_model = fields.Many2one(
        comodel_name='x_boiler_models',
        string='Typ ',
        tracking=True,
        ondelete='set null',
    )
    x_company = fields.Many2one(
        comodel_name='res.company',
        string='Company ',
        default=lambda self: self.env.company.id,
        tracking=True,
        ondelete='set null',
    )
    x_customer = fields.Many2one(
        comodel_name='res.partner',
        string='Kunde ',
        tracking=True,
        ondelete='set null',
    )
    x_manufacturing_number = fields.Many2one(
        comodel_name='helpdesk.tag',
        string='Herstell-Nr. ',
        tracking=True,
    )

    # Float fields
    x_capacity = fields.Float(string='Inhalt (l) ', tracking=True, )
    x_max_operating_pressure = fields.Float(string='Zul. Betriebsüberdruck (bar) ', tracking=True, )
    x_max_steam_production_full_load = fields.Float(string='Zul. Dampferzeugung Volllast (kg/h) ',
                                                    tracking=True, )
    x_max_steam_production_partial_load = fields.Float(
        string='Zul. Dampferzeugung Teillast (kg/h) ', tracking=True, )
    x_nominal_heat_output = fields.Float(string='Nennwärmeleistung (kw/h) ', tracking=True, )
    x_test_overpressure = fields.Float(string='Prüfüberdruck (bar) ', tracking=True, )

    # Integer field
    x_manufacturing_year = fields.Integer(string='Herstelljahr ', tracking=True,
                                          ondelete='set null', )

    # Char field
    x_name = fields.Char(string='Name ', tracking=True, )

    # HTML field
    x_list_of_contents = fields.Html(
        string='Inhaltsverzeichnis ',
        compute='_compute_list_of_contents',
        readonly=True,
    )

    # Many2many field
    x_sale_orders = fields.Many2many(
        comodel_name='sale.order',
        string='Verkaufsaufträge ',
        tracking=True,
    )

    @api.depends('x_list_of_contents')
    def _compute_list_of_contents(self):
        def add_line_with_columns(number, name, group, component, doctype):
            string = "<tr>"
            string += f"<td>{str(number) if number else ''}</td>"
            string += f"<td>{str(name) if name else ''}</td>"
            string += f"<td>{str(group) if group else ''}</td>"
            string += f"<td>{str(component) if component else ''}</td>"
            string += f"<td>{str(doctype) if doctype else ''}</td>"
            string += "</tr>"
            return string

        for record in self:
            html = ""

            html += '<div style="text-align: right;">'
            html += datetime.date.today().strftime('%d.%m.%Y')
            html += '</div>'

            html += "<h2>Inhaltsverzeichnis</h2><br/>"
            html += '<table width="100%" class="table table-borderless">'

            documents_considered = []
            chapter_number = 1
            last_chapter_id = ""

            html += add_line_with_columns("<em>#</em>", "<em>Bezeichnung</em>",
                                          "<em>Baugruppe</em>",
                                          "<em>Komponente</em>", "<em>Typ</em>")

            x_bb_chapters = record.env['x_bb_chapter'].sudo().search([('id', '>', 0)],
                                                                     order='x_sequence asc')
            for x_bb_chapter in x_bb_chapters:
                documents = record.env['x_bb_document'].sudo().search([
                    ('x_boiler_book_bb', '=', record.id),
                    ('x_bb_chapter', '=', x_bb_chapter.id),
                    ('x_share_customer', '=', True),
                    ('x_name', '!=', "Inhaltsverzeichnis"),
                ])

                count_documents = False
                for document in documents:
                    if document.x_attachment_uploads:  # or document.x_attachments_link
                        count_documents = True

                if count_documents:
                    # create new chapter
                    if x_bb_chapter.id != last_chapter_id:
                        html += "<tr><td colspan='5'><h5><strong>" + str(
                            chapter_number) + ". " + x_bb_chapter.x_name + "</strong></h5></td></tr>"
                        document_number = 1
                        last_chapter_id = x_bb_chapter.id

                    documents_arr = []
                    for document in documents:
                        if document.x_attachment_uploads:
                            if not document.x_bb_component:
                                component = "000aaa"
                            else:
                                component = document.x_bb_component.x_name
                            documents_arr.append(
                                [document, document.x_bb_component_main.x_name, component,
                                 document.x_bb_doctype.x_name,
                                 document.x_name])

                    if documents_arr:
                        # documents_arr = sorted(documents_arr, key=lambda row: (row[1], row[2], row[3], row[4]))
                        documents_arr = sorted(
                            documents_arr,
                            key=lambda row: (
                                str(row[1]) if row[1] else "",
                                str(row[2]) if row[2] else "",
                                str(row[3]) if row[3] else "",
                                str(row[4]) if row[4] else ""
                            )
                        )

                    for document_arr in documents_arr:
                        document = document_arr[0]
                        number = str(chapter_number) + "." + str(document_number)
                        name = document.x_name
                        group = document.x_bb_component_main.x_name
                        component = document.x_bb_component.x_name
                        doctype = document.x_bb_doctype.x_name
                        html += add_line_with_columns(number, name, group, component, doctype)
                        if document.x_document_number != number:
                            document.sudo().write({'x_document_number': number})

                        document_number += 1
                    chapter_number += 1

            html += "</table"

            record['x_list_of_contents'] = html
