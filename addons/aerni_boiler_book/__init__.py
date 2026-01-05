from . import models


def pre_init_hook(env_or_cr):
    """
    Pre-init hook to update ir_model_data entries before module installation.
    This ensures Studio-generated records are properly assigned to this module.

    Args:
        env_or_cr: Can be either Environment or cursor depending on Odoo version
    """
    from . import  hooks


    # Handle both Environment object and cursor
    if hasattr(env_or_cr, 'cr'):
        # It's an Environment object
        cr = env_or_cr.cr
    else:
        # It's already a cursor
        cr = env_or_cr

    try:
        hooks.replace_studio_views_module(cr)
        hooks.replace_studio_module_for_models(cr)
        hooks.replace_studio_views_module_all(cr)
        hooks.replace_studio_server_module(cr)
        hooks.replace_studio_report_actions_module(cr)


    except Exception as e:
        import traceback
        traceback.print_exc()
        raise