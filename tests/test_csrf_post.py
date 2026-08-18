import re
from agromart.models import User, Product, CartItem, Order


def get_csrf_token(data_bytes):
    m = re.search(rb'name=["\']csrf_token["\'].*?value=["\']([^"\']+)["\']', data_bytes, re.S)
    if m:
        return m.group(1).decode()
    return None


def login(client, email, password):
    r = client.get('/auth/login')
    token = get_csrf_token(r.data)
    resp = client.post('/auth/login', data={'email': email, 'password': password, 'csrf_token': token})
    return resp


from agromart.extentions import db

def create_farmer_and_product(app):
    with app.app_context():
        farmer = User(name='Farmer', email='farmer@example.com', role='farmer')
        farmer.set_password('Farmer123')
        db.session.add(farmer)
        db.session.flush()  # ensure farmer.id is set
        product = Product(name='Test Fruit', category='Fruits', price=10.0, quantity_available=100, farmer_id=farmer.id, is_active=True)
        db.session.add(product)
        db.session.commit()
        # Return detached-safe primitives
        return farmer.email, product.id, product.price


def create_trader(app):
    with app.app_context():
        r = User(name='Trader', email='trader@example.com', role='trader')
        r.set_password('Trader123')
        db.session.add(r)
        db.session.commit()
        return r.email, r.id


def test_add_to_cart_and_checkout_with_csrf(client, app):
    farmer_email, product_id, product_price = create_farmer_and_product(app)
    trader_email, trader_id = create_trader(app)

    # login
    resp = login(client, trader_email, 'Trader123')
    assert resp.status_code in (302, 303)

    # Get product detail to obtain csrf
    r = client.get(f'/products/{product_id}')
    assert r.status_code == 200
    token = get_csrf_token(r.data)
    assert token is not None

    # Add to cart with minimum order (Fruits -> min 50)
    resp = client.post(f'/cart/add/{product_id}', data={'quantity': '50', 'csrf_token': token})
    assert resp.status_code in (302, 303)

    # Cart item should exist
    with app.app_context():
        item = CartItem.query.filter_by(user_id=trader_id, product_id=product_id).first()
        assert item is not None
        assert item.quantity == 50

    # Go to checkout page to get csrf
    r = client.get('/cart/checkout')
    assert r.status_code == 200
    token = get_csrf_token(r.data)
    assert token is not None

    # Post to checkout
    resp = client.post('/cart/checkout', data={'payment_method': 'COD', 'csrf_token': token})
    assert resp.status_code in (302, 303)

    # Order should exist and cart should be empty
    with app.app_context():
        order = Order.query.filter_by(trader_id=trader_id).first()
        assert order is not None
        assert order.total_amount == 50 * product_price
        item = CartItem.query.filter_by(user_id=trader_id).first()
        assert item is None


def test_add_to_cart_without_csrf_fails(client, app):
    farmer_email, product_id, product_price = create_farmer_and_product(app)
    trader_email, trader_id = create_trader(app)

    # login
    resp = login(client, trader_email, 'Trader123')
    assert resp.status_code in (302, 303)

    # Post to add_to_cart WITHOUT csrf
    resp = client.post(f'/cart/add/{product_id}', data={'quantity': '50'})
    # Should redirect (CSRFError handler redirects) and not add to cart
    assert resp.status_code in (302, 303)

    with app.app_context():
        item = CartItem.query.filter_by(user_id=trader_id, product_id=product_id).first()
        assert item is None
