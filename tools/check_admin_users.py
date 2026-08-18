import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from agromart import create_app
app = create_app()
# Check if endpoint 'admin.users' exists
endpoints = [r.endpoint for r in app.url_map.iter_rules()]
print('admin.users' in endpoints)
# Print rules matching /admin/users
matches = [r for r in app.url_map.iter_rules() if r.rule == '/admin/users']
for r in matches:
    print('Found rule:', r.rule, 'methods:', r.methods, 'endpoint:', r.endpoint)

# Try url_for
with app.test_request_context():
    try:
        from flask import url_for
        print('url_for admin.users ->', url_for('admin.users'))
    except Exception as e:
        print('url_for error', e)
