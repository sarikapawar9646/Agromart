import os, sys, re
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from agromart import create_app
from agromart.extentions import db

class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = 'test'
    WTF_CSRF_ENABLED = True
    UPLOAD_FOLDER = os.path.join(os.getcwd(), 'test_uploads')

os.makedirs(TestConfig.UPLOAD_FOLDER, exist_ok=True)

app = create_app(config_class=TestConfig)
app.testing = True

with app.app_context():
    db.create_all()

with app.test_client() as c:
    def get_csrf(data):
        m = re.search(rb'name=["\']csrf_token["\'].*?value=["\']([^"\']+)["\']', data, re.S)
        return m.group(1).decode() if m else None

    results = []

    try:
        # Register farmer
        r = c.get('/auth/register/farmer')
        token = get_csrf(r.data)
        resp = c.post('/auth/register/farmer', data={
            'name':'Farm A','email':'farma@example.com','password':'Abcd1234','confirm':'Abcd1234',
            'phone':'9999999999','village':'X','taluka':'Solapur','district':'Solapur','csrf_token':token
        }, follow_redirects=False)
        results.append(('register_farmer', resp.status_code, resp.headers.get('Location')))

        # Login farmer
        r = c.get('/auth/login')
        token = get_csrf(r.data)
        resp = c.post('/auth/login', data={'email':'farma@example.com','password':'Abcd1234','csrf_token':token}, follow_redirects=False)
        results.append(('login_farmer', resp.status_code, resp.headers.get('Location')))

        # Add product as farmer
        r = c.get('/farmer/products/new')
        token = get_csrf(r.data)
        post_data = {
            'name':'Test Potato','description':'Tasty','category':'Vegetables','price':'20.5','quantity':'100','csrf_token':token
        }
        resp = c.post('/farmer/products/new', data=post_data, follow_redirects=False)
        results.append(('farmer_add_product', resp.status_code, resp.headers.get('Location')))

        # Logout
        r = c.get('/auth/logout')
        results.append(('logout_farmer', r.status_code))

        # Register trader
        r = c.get('/auth/register/trader')
        token = get_csrf(r.data)
        resp = c.post('/auth/register/trader', data={
            'name':'Trader A','email':'trader@example.com','password':'Abcd1234','confirm':'Abcd1234','phone':'8888888888','address':'Addr','csrf_token':token
        }, follow_redirects=False)
        results.append(('register_trader', resp.status_code, resp.headers.get('Location')))

        # Login trader
        r = c.get('/auth/login')
        token = get_csrf(r.data)
        resp = c.post('/auth/login', data={'email':'trader@example.com','password':'Abcd1234','csrf_token':token}, follow_redirects=False)
        results.append(('login_trader', resp.status_code, resp.headers.get('Location')))

        # View products list
        r = c.get('/products')
        results.append(('products_list', r.status_code, b'Test Potato' in r.data))

        # Find product id from link in product list
        m = re.search(rb'/products/(\d+)', r.data)
        product_id = m.group(1).decode() if m else None
        results.append(('found_product_id', product_id))

        # View product detail
        if product_id:
            r = c.get(f'/products/{product_id}')
            results.append(('product_detail', r.status_code, b'Test Potato' in r.data))

            # Add to cart (need csrf from product detail form)
            token = get_csrf(r.data)
            resp = c.post(f'/cart/add/{product_id}', data={'quantity':'50','csrf_token':token}, follow_redirects=False)
            results.append(('add_to_cart', resp.status_code, resp.headers.get('Location')))

            # Go to cart
            r = c.get('/cart/')
            results.append(('view_cart', r.status_code, b'Test Potato' in r.data))

            # Checkout - get csrf from cart page if needed
            token = get_csrf(r.data)
            resp = c.post('/cart/checkout', data={'payment_method':'COD','csrf_token':token}, follow_redirects=False)
            results.append(('checkout', resp.status_code, resp.headers.get('Location')))

    except Exception as e:
        results.append(('exception', str(e)))

    for r in results:
        print(r)
