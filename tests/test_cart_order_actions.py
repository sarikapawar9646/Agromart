import re
from agromart.extentions import db
from agromart.models import User, Product, CartItem, Order, OrderItem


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


def create_farmer_and_product(app, qty=200):
    with app.app_context():
        farmer = User(name='Farmer2', email='farmer2@example.com', role='farmer')
        farmer.set_password('Farmer123')
        db.session.add(farmer)
        db.session.flush()
        product = Product(name='Test Veg', category='Vegetables', price=20.0, quantity_available=qty, farmer_id=farmer.id, is_active=True)
        db.session.add(product)
        db.session.commit()
        return farmer.email, product.id, product.price


def create_trader(app):
    with app.app_context():
        r = User(name='Trader2', email='trader2@example.com', role='trader')
        r.set_password('Trader123')
        db.session.add(r)
        db.session.commit()
        return r.email, r.id


def test_update_and_remove_cart_item_with_csrf(client, app):
    farmer_email, product_id, product_price = create_farmer_and_product(app)
    trader_email, trader_id = create_trader(app)

    # login
    resp = login(client, trader_email, 'Trader123')
    assert resp.status_code in (302, 303)

    # get product detail csrf and add to cart
    r = client.get(f'/products/{product_id}')
    token = get_csrf_token(r.data)
    resp = client.post(f'/cart/add/{product_id}', data={'quantity': '50', 'csrf_token': token})
    assert resp.status_code in (302, 303)

    # get cart page to obtain csrf for update/remove
    r = client.get('/cart/')
    assert r.status_code == 200
    token = get_csrf_token(r.data)
    assert token is not None

    # find the cart item id
    with app.app_context():
        item = CartItem.query.filter_by(user_id=trader_id, product_id=product_id).first()
        assert item is not None
        item_id = item.id

    # update quantity to 100
    resp = client.post(f'/cart/update/{item_id}', data={'quantity': '100', 'csrf_token': token})
    assert resp.status_code in (302, 303)

    with app.app_context():
        item = CartItem.query.get(item_id)
        assert item.quantity == 100

    # remove item
    resp = client.post(f'/cart/remove/{item_id}', data={'csrf_token': token})
    assert resp.status_code in (302, 303)

    with app.app_context():
        item = CartItem.query.get(item_id)
        assert item is None


def test_update_and_remove_cart_item_without_csrf_fails(client, app):
    farmer_email, product_id, product_price = create_farmer_and_product(app)
    trader_email, trader_id = create_trader(app)

    # login
    resp = login(client, trader_email, 'Trader123')
    assert resp.status_code in (302, 303)

    # add to cart
    r = client.get(f'/products/{product_id}')
    token = get_csrf_token(r.data)
    resp = client.post(f'/cart/add/{product_id}', data={'quantity': '50', 'csrf_token': token})
    assert resp.status_code in (302, 303)

    with app.app_context():
        item = CartItem.query.filter_by(user_id=trader_id, product_id=product_id).first()
        assert item is not None
        item_id = item.id

    # attempt update without csrf
    resp = client.post(f'/cart/update/{item_id}', data={'quantity': '80'})
    assert resp.status_code in (302, 303)

    # ensure quantity unchanged
    with app.app_context():
        item = CartItem.query.get(item_id)
        assert item.quantity == 50

    # attempt remove without csrf
    resp = client.post(f'/cart/remove/{item_id}', data={})
    assert resp.status_code in (302, 303)

    with app.app_context():
        item = CartItem.query.get(item_id)
        assert item is not None


def test_confirm_order_with_and_without_csrf(client, app):
    # Create trader and a pending order directly in DB
    _, product_id, _ = create_farmer_and_product(app)
    trader_email, trader_id = create_trader(app)

    with app.app_context():
        # create pending order
        order = Order(trader_id=trader_id, total_amount=200.0, status='Pending', payment_status='Pending', payment_method='Online')
        db.session.add(order)
        db.session.flush()
        oi = OrderItem(order_id=order.id, product_id=product_id, quantity=10, unit_price=20.0)
        db.session.add(oi)
        db.session.commit()
        order_id = order.id

    # login
    resp = login(client, trader_email, 'Trader123')
    assert resp.status_code in (302, 303)

    # GET order detail to extract csrf
    r = client.get(f'/orders/{order_id}')
    assert r.status_code == 200
    token = get_csrf_token(r.data)
    assert token is not None

    # confirm with csrf
    resp = client.post(f'/orders/{order_id}/confirm', data={'csrf_token': token})
    assert resp.status_code in (302, 303)

    with app.app_context():
        o = Order.query.get(order_id)
        assert o.status == 'Confirmed'

    # create another pending order to test without csrf
    with app.app_context():
        order2 = Order(trader_id=trader_id, total_amount=100.0, status='Pending', payment_status='Pending')
        db.session.add(order2)
        db.session.commit()
        order2_id = order2.id

    # attempt confirm without csrf
    resp = client.post(f'/orders/{order2_id}/confirm', data={})
    assert resp.status_code in (302, 303)

    with app.app_context():
        o2 = Order.query.get(order2_id)
        # should remain Pending
        assert o2.status == 'Pending'


def test_cancel_order_restores_stock(client, app):
    # Create farmer, product and a confirmed order
    farmer_email, product_id, product_price = create_farmer_and_product(app, qty=50)
    trader_email, trader_id = create_trader(app)

    with app.app_context():
        # reduce product qty to simulate purchase
        p = Product.query.get(product_id)
        p.quantity_available -= 20
        db.session.flush()

        # Create a pending order (so the UI shows confirm/cancel forms and CSRF tokens)
        order = Order(trader_id=trader_id, total_amount=20 * product_price, status='Pending', payment_status='Pending')
        db.session.add(order)
        db.session.flush()
        oi = OrderItem(order_id=order.id, product_id=product_id, quantity=20, unit_price=product_price)
        db.session.add(oi)
        db.session.commit()
        order_id = order.id
        before_qty = Product.query.get(product_id).quantity_available

    # login
    resp = login(client, trader_email, 'Trader123')
    assert resp.status_code in (302, 303)

    # get order page csrf
    r = client.get(f'/orders/{order_id}')
    token = get_csrf_token(r.data)
    assert token is not None

    # cancel with csrf
    resp = client.post(f'/orders/{order_id}/cancel', data={'csrf_token': token})
    assert resp.status_code in (302, 303)

    with app.app_context():
        o = Order.query.get(order_id)
        assert o.status == 'Cancelled'
        p = Product.query.get(product_id)
        assert p.quantity_available == before_qty + 20

    # attempt cancel without csrf on a non-cancelable order (already cancelled)
    resp = client.post(f'/orders/{order_id}/cancel', data={})
    assert resp.status_code in (302, 303)


def test_trader_orders_page_has_cancel_button(client, app):
    # Create a pending order for a trader and verify the trader orders page shows a Cancel button and CSRF
    farmer_email, product_id, product_price = create_farmer_and_product(app)
    trader_email, trader_id = create_trader(app)

    with app.app_context():
        order = Order(trader_id=trader_id, total_amount=10 * product_price, status='Pending')
        db.session.add(order)
        db.session.commit()
        order_id = order.id

    # login as trader
    resp = login(client, trader_email, 'Trader123')
    assert resp.status_code in (302, 303)

    r = client.get('/trader/orders')
    assert r.status_code == 200
    # Ensure cancel form action and the csrf_token input are present for the order
    assert f'/orders/{order_id}/cancel' in r.get_data(as_text=True)
    assert 'name="csrf_token"' in r.get_data(as_text=True)
