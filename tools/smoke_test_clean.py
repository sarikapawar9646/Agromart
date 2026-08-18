import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from agromart import create_app

app = create_app()
app.testing = True
app.debug = False

endpoints = ['/', '/products', '/auth/register/farmer', '/auth/register/trader', '/auth/login', '/cart/', '/trader/dashboard', '/farmer/dashboard']

with app.test_client() as c:
    for ep in endpoints:
        try:
            r = c.get(ep)
            csrf_present = b'csrf_token' in r.data or b'name="csrf_token"' in r.data
            print(f"{ep}: status={r.status_code}, csrf_present={csrf_present}")
        except Exception as e:
            print(f"{ep}: EXCEPTION {e}")

    # Try POST /auth/register/trader with missing csrf
    try:
        r = c.post('/auth/register/trader', data={'name':'Test','email':'t@example.com','password':'Abcd1234','phone':'9999999999','taluka':'Solapur'})
        print(f"POST /auth/register/trader no csrf: status={r.status_code}, contains_csrf_error={'csrf' in r.data.decode().lower()}")
    except Exception as e:
        print(f"POST /auth/register/trader no csrf: EXCEPTION {e}")
