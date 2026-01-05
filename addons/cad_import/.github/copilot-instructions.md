Please write code that is compatible with Odoo 17.0. Double check you are using the correct API, methods and names for this version.
The code should be written in Python and follow Odoo's coding standards.
The code should be placed in the custom_addons directory. For each app we create a new folder.
The code should be a complete Odoo module that can be installed and run.

Standard folder structure
my_custom_module/
├── __init__.py
├── __manifest__.py
├── models/
│   ├── __init__.py
│   └── my_model.py
├── views/
│   └── my_model_views.xml
├── security/
│   ├── ir.model.access.csv
│   └── security.xml


Security
Define access rights in ir.model.access.csv.
Use security.xml for record rules.
Always restrict access properly—never assume the UI will handle security.

Views and UI
Generate form, tree, search and kanban views.
Use xpath for view inheritance to ensure upgrades and compatibility.
Keep XML IDs unique and well-named (e.g., view_form_my_model).

Documentation and Comments
Include module-level README (with purpose, usage, dependencies).

Comment non-trivial logic, especially in computed fields and constraints.

Don't override core behavior unnecessarily.
Don’t hardcode IDs (use XML IDs instead).

Variable names and comments in code should always be English. Strings should be German. Names of Server Actions should be in German.

fields
Field names should be in English, but the string representation should be in German.
When a field is created from one app for another (already existing model), describe in the field "help" to which app this field belongs. Use the technical name of the app.

After making changes run these commands to update the app:
docker-compose restart odoo17
docker-compose exec odoo17 odoo -u cad_import --stop-after-init
When making xml changes it is required to update the app in the Odoo UI

Use this command to remove cached Bytecode:
docker-compose exec odoo17 bash -c "find /mnt/extra-addons/*addon_name* -name '__pycache__' -type d -exec rm -rf {} +"