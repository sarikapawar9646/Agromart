import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from agromart import create_app
app = create_app()
with app.test_client() as c:
    r = c.get('/admin/users', follow_redirects=False)
    print('status', r.status_code)
    print('location', r.headers.get('Location'))
    r2 = c.get('/admin/users', follow_redirects=True)
    print('status with follow', r2.status_code)
    print('data len', len(r2.data))
    print('contains login form?', b'<form' in r2.data and b'login' in r2.data.lower())
