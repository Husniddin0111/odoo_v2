#!/usr/bin/env python3
"""
Fix missing HTML description fields in welding_procedure_specification table
Run this from Odoo shell to add the missing columns
"""

def fix_missing_html_fields(env):
    """Add missing HTML description field columns"""
    cr = env.cr
    
    print("Checking and fixing missing HTML description fields...")
    
    # Check if z_image_connection_description column exists
    cr.execute("""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name = 'z_welding_procedure_specification' 
        AND column_name = 'z_image_connection_description'
    """)
    
    if not cr.fetchone():
        print("Adding missing z_image_connection_description column...")
        cr.execute("""
            ALTER TABLE z_welding_procedure_specification 
            ADD COLUMN z_image_connection_description TEXT
        """)
        print("✓ z_image_connection_description column added")
    else:
        print("✓ z_image_connection_description column already exists")
    
    # Check if z_image_welding_sequence_description column exists
    cr.execute("""
        SELECT column_name 
        FROM information_schema.columns 
        WHERE table_name = 'z_welding_procedure_specification' 
        AND column_name = 'z_image_welding_sequence_description'
    """)
    
    if not cr.fetchone():
        print("Adding missing z_image_welding_sequence_description column...")
        cr.execute("""
            ALTER TABLE z_welding_procedure_specification 
            ADD COLUMN z_image_welding_sequence_description TEXT
        """)
        print("✓ z_image_welding_sequence_description column added")
    else:
        print("✓ z_image_welding_sequence_description column already exists")
    
    # Commit the schema changes
    cr.commit()
    print("Database schema updated successfully!")
    print("The HTML description fields should now work in both form and report.")

if __name__ == '__main__':
    # This script should be run from within Odoo shell
    # Example: 
    # $ odoo shell -d your_database
    # >>> exec(open('/path/to/fix_html_fields.py').read())
    # >>> fix_missing_html_fields(env)
    
    try:
        # Try to access env (when run from Odoo shell)
        fix_missing_html_fields(env)
    except NameError:
        print("This script must be run from within Odoo shell environment.")
        print("Run: odoo shell -d your_database")
        print("Then: exec(open('fix_html_fields.py').read())")