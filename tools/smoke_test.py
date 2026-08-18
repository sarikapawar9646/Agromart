from agromart import create_app

app = create_app()
app.testing = True

endpoints = ['/', '/products', '/auth/register/farmer', '/auth/register/trader', '/auth/login', '/cart/', '/trader/dashboard', '/farmer/dashboard']

with app.test_client() as c:
    results = {}
    for ep in endpoints:
        r = c.get(ep)
        results[ep] = (r.status_code, b'csrf_token' in r.data or b'name="csrf_token"' in r.data)

    # Try a POST to register_trader with missing csrf to see error handling
    r_post_no_csrf = c.post('/auth/register/trader', data={'name':'Test','email':'t@example.com','password':'Abcd1234','phone':'9999999999','taluka':'Solapur'})
    results['POST /auth/register/trader no csrf'] = (r_post_no_csrf.status_code, b'missing or invalid csrf' in r_post_no_csrf.data.lower() or b'csrf' in r_post_no_csrf.data.lower())


for k,v in results.items():
    print(f"{k}: status={v[0]}, csrf_present={v[1]}")
