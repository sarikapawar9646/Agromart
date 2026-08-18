import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from agromart import create_app

app = create_app()
app.testing = True

with app.test_client() as c:
    r = c.get('/auth/register/farmer')
    print('GET status', r.status_code)
    csrf = None
    import re
    m = re.search(rb'name="csrf_token" value="([^"]+)"', r.data)
    if m:
        csrf = m.group(1).decode()
    print('csrf', csrf)
    print('\nGET HTML snippet:\n', r.data.decode()[:4000])
    resp = c.post('/auth/register/farmer', data={
        'name': 'Alice',
        'email': 'invalid-email',
        'password': 'Abcd1234',
        'confirm': 'Abcd1234',
        'phone': '9999999999',
        'village': 'X',
        'taluka': 'Solapur',
        'district': 'Solapur',
        'csrf_token': csrf
    }, follow_redirects=False)
    print('POST status', resp.status_code)
    print('Location', resp.headers.get('Location'))
    print('data snippet', resp.data[:400])
