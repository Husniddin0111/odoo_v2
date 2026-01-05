"""
Pre-init hooks for aerni_boiler_book module
These functions run BEFORE module installation to update ir_model_data entries
"""


def replace_studio_views_module(cr):
    """Update module for studio views related to boiler book models"""

    cr.execute("""
        UPDATE ir_model_data imd
        SET module = 'aerni_boiler_book'
        FROM ir_ui_view v
        WHERE imd.res_id = v.id
          AND imd.model = 'ir.ui.view'
          AND (imd.module LIKE 'studio_customization%%' OR imd.module LIKE '__export__%%')
          AND (v.model LIKE 'x_bb_%%' OR v.model LIKE 'x_boiler_book_bb' OR v.model LIKE 'x_boiler_models')
    """)


def replace_studio_module_for_models(cr):
    """Update module for specific Studio-generated ir.model entries"""

    update_mapping = {
        'baugruppe_66117b3a-9be5-4a72-8253-92d84ed06013': 'model_x_bb_component_main',
        'kesselbuch_0b1a797a-7ad7-446e-9b15-f487403fcb38': 'model_x_boiler_book_bb',
        'kesselbuch_dokument_be46d3c5-cbef-4583-8984-c179406830f6': 'model_x_bb_document',
        'kesselbuch_dokumentt_fce19a44-d4f3-4424-b731-a36ee0b4741f': 'model_x_bb_doctype',
        'kesselbuch_komponent_926074f7-c3b8-4a41-a652-312d1f5b9ee6': 'model_x_bb_component',
        'ir_model_1961_d56ce57a': 'model_x_boiler_models',
        'ir_model_1963_d079423e': 'model_x_bb_chapter',
    }

    updated_total = 0
    for old_name, new_name in update_mapping.items():
        cr.execute("""
            UPDATE ir_model_data
            SET name = %s,
                module = 'aerni_boiler_book',
                noupdate = true
            WHERE name = %s
        """, (new_name, old_name))

        updated_total += cr.rowcount


def replace_studio_views_module_all(cr):
    """Update module for all boiler book related view IDs"""

    all_boiler_book_related_ids = [
        'ir_act_server_2652_b0955d06', 'ir_act_server_copy_attachments',
        'ir_act_server_3004_29db06d8', 'ir_act_server_3000_f445b8a2',
        'report_paperformat_13_332002d3',
        'kesselbuch_report_ceb2c484-28f1-4062-9fb4-3cb661bd44f8',
        'kesselbuch_bericht_4d7091c0-4c8a-41c7-a311-558a01f3b08e',
        'studio_report_docume_929b52e3-2601-4cb3-b6bf-60f775fa4f41_document',
        'studio_main_report_0b13eee6-e09b-449e-8cdf-d85f31b9cbb1',
        'studio_report_docume_1e22d549-db95-47ef-b42b-b29e03c78c47_document',
        'studio_main_report_337460bc-1ed5-4cdb-8cad-b9c027c2334a',
        'default_form_view_fo_5749b9ec-ffad-4336-9406-fa2970b6e46b',
        'default_tree_view_fo_fc34e53d-665a-4db0-988c-e5b497d155f6',
        'odoo_studio_default__241f3053-f4ac-4187-b760-ccb4ff3ebcf6',
        'dokumenttyp_cf3b4a3a-1eab-49fb-bfb9-f280e27e2eb2',
        'default_form_view_fo_f19b4af3-80b9-484b-9253-33ae95544fc9',
        'odoo_studio_default__491a5277-d97b-4f98-8ab0-6b54570eb12b',
        'baugruppe_e9cdcdc9-a814-4732-8b41-36d4493a7868',
        'ir_act_server_2525_2bc44fcc',
        'default_tree_view_fo_d94f9b93-f7ba-492c-98c5-e41d009ccfc1',
        'default_form_view_fo_5bac34b9-7eda-4d21-91e3-762ccbcc2ee6',
        'ir_ui_view_5310_2d48b643',
        'odoo_studio_x_boiler_937a2286-7f84-447f-9f65-875d789aef9b',
        'odoo_studio_default__82f0416e-32a1-45da-a0e9-0fe2ee0db867',
        'odoo_studio_default__6df9cd62-1e7d-4594-85bd-070dcd29f19f',
        'kesselbuch_c257c2b1-578c-489b-802a-48bc8366145b',
        'kesselbuch_15c683c8-b09b-4b44-979e-54e776341ea6',
        'kesselbuch_846e2403-5932-46a2-bc42-c0b67ecc7941',
        'kesselbuch_5f7494a1-291b-4fb7-a9b3-be3515f69cdc',
        'kesselbuch_d157762d-adeb-44c0-bbcb-18067e5e3843',
        'kesselbuch_8a4c8694-901b-41ee-b93b-a7428d7a37b3',
        'kesselbuch_f8aff1cf-d167-4d1b-a7e8-6d7d0e866e55',
        'default_tree_view_fo_9cdd5816-b28b-4f42-91a2-a5ee3d499c81',
        'odoo_studio_default__aadaf788-3732-4997-a6e2-aa72b3bb7fd7',
        'kesselbuch_kapitel_65ab9cine9-4ba7-4f3e-8866-ec0b1f514628',
        'default_form_view_fo_1640d7c5-7ce2-4a4d-a97b-298b971fccbd',
        'odoo_studio_default__05d756fe-6bc5-47aa-9b18-18b12b696d36',
        'komponente_58c6dae0-9d0d-4f97-a3a4-516f5a867a45',
        'default_tree_view_fo_df7709f0-bb81-47a7-b2bb-4ce12b87fe7c',
        'ir_ui_view_5314_2f09fc68', 'ir_ui_view_7070_4aaeb268',
        'ir_ui_view_5313_d850142b',
        'default_search_view__fbb023dc-712c-4d91-b3af-cfc32b04e028',
        'ir_ui_view_7069_b3936365',
        'odoo_studio_default__75540c26-1003-4629-bf2d-b3170fff09c4',
        'odoo_studio_x_bb_doc_4ac66eaa-d923-463e-b72c-29ee6014a48c',
        'alle_dokumente_0d6e9c57-3ebf-4bf4-9ca5-53db3e24468d',
        'kesselbuch_kesselbuc_b59c4246-ecd4-4e47-bf51-71477b0ba3df',
        'kesselbuch_dokumentt_4ecb4b8c-bbd8-4e6a-83c8-ef51b594e06d',
        'kesselbuch_baugruppe_3e99947c-eabf-4c9a-a6b1-9610b060d893',
        'kesselbuch_komponent_035b391e-dfa0-4c7e-8894-318db678974b',
        'kesselbuch_kesselbuc_d7425ecf-d92e-4421-96a9-b07aba77f044',
        'kesselbuch_alle_doku_9b2fce4b-0d3a-4c9b-8d81-ce24f736bccd',
        'kesselbuch_e905714d-e8b3-43fe-ad69-1487cadaca26',
        'res_groups_172_ee6ac9fb'
    ]

    # Handle empty list or single item case for SQL IN clause
    if not all_boiler_book_related_ids:
        return

    # Format for SQL IN clause - need at least 2 items for tuple or use different approach
    if len(all_boiler_book_related_ids) == 1:
        placeholders = f"('{all_boiler_book_related_ids[0]}')"
    else:
        placeholders = str(tuple(all_boiler_book_related_ids))

    query = f"""
        UPDATE ir_model_data
        SET module = 'aerni_boiler_book'
        WHERE name IN {placeholders}
          AND (module LIKE 'studio_customization%%' OR module LIKE '__export__%%')
    """

    cr.execute(query)


def replace_studio_server_module(cr):
    """Update module for server actions"""

    all_boiler_book_server_related_ids = [
        "ir_act_server_3025_51d98bba",
        "ir_act_server_2537_0a5ae619",
        "ir_act_server_2652_b0955d06",
        "ir_act_server_2653_edd7e165",
        "ir_act_server_2549_1128db7a",
        "ir_act_server_3056_dc1bd1c7",
        "ir_act_server_3004_29db06d8",
        "ir_act_server_3000_f445b8a2",
        "ir_act_server_2525_2bc44fcc"
    ]

    # Convert list to properly quoted SQL string
    ids_sql = ', '.join(f"'{x}'" for x in all_boiler_book_server_related_ids)

    query = f"""
        UPDATE ir_model_data
        SET module = 'aerni_boiler_book'
        WHERE name IN ({ids_sql})
          AND model = 'ir.actions.server'
          AND (module LIKE 'studio_customization%%' OR module LIKE '__export__%%')
    """

    cr.execute(query)


def replace_studio_report_actions_module(cr):
    """Update module for report actions"""

    all_boiler_book_report_action_related_ids = [
        'kesselbuch_bericht_4d7091c0-4c8a-41c7-a311-558a01f3b08e',
        'kesselbuch_report_ceb2c484-28f1-4062-9fb4-3cb661bd44f8'
    ]

    # Format for SQL IN clause
    if len(all_boiler_book_report_action_related_ids) == 1:
        placeholders = f"('{all_boiler_book_report_action_related_ids[0]}')"
    else:
        placeholders = str(tuple(all_boiler_book_report_action_related_ids))

    query = f"""
        UPDATE ir_model_data
        SET module = 'aerni_boiler_book'
        WHERE name IN {placeholders}
          AND model = 'ir.actions.report'
          AND (module LIKE 'studio_customization%%' OR module LIKE '__export__%%')
    """

    cr.execute(query)
