import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from agromart import create_app
from agromart.extentions import db
from agromart.models import Product, User
app = create_app()
app.testing = True
with app.app_context():
    db.create_all()
    u = User.query.filter_by(email='farmer1@example.com').first()
    if not u:
        u = User(name='Farmer1', email='farmer1@example.com', role='farmer', is_active=True)
        u.set_password('Abcd1234')
        db.session.add(u)
        db.session.commit()
    p = Product(name='Test Potato', description='Tasty', category='Vegetables', price=20.5, quantity_available=100, is_active=True, farmer_id=u.id)
    db.session.add(p)
    db.session.commit()
    pid = p.id
    with app.test_client() as c:
        # Create a trader user and log in to see the add-to-cart form rendered
        trader = User.query.filter_by(email='trader1@example.com').first()
        if not trader:
            trader = User(name='Trader1', email='trader1@example.com', role='trader', is_active=True)
            trader.set_password('Abcd1234')
            db.session.add(trader)
            db.session.commit()

        login_resp = c.post('/auth/login', data={'email': 'trader1@example.com', 'password': 'Abcd1234'})
        print('login_status', login_resp.status_code)

        r = c.get(f'/products/{pid}')
        print('status', r.status_code)
        print('csrf_present', b'csrf_token' in r.data or b'name="csrf_token"' in r.data)
        print(r.data.decode()[:400])
