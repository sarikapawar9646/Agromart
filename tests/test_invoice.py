from agromart.extentions import db
from agromart.models import User, Product, Order, OrderItem, Invoice
import re


def test_invoice_generated_on_confirm(client, app):
    # create users and product
    with app.app_context():
        farmer = User(name='FarmerX', email='farmerx@example.com', role='farmer')
        farmer.set_password('Farmer123')
        db.session.add(farmer)
        db.session.flush()
        product = Product(name='TestProd', category='Veg', price=100.0, quantity_available=100, farmer_id=farmer.id)
        db.session.add(product)
        db.session.commit()

        trader = User(name='TraderX', email='traderx@example.com', role='trader')
        trader.set_password('Trader123')
        db.session.add(trader)
        db.session.commit()

        # create pending order with one item
        order = Order(trader_id=trader.id, total_amount=200.0, status='Pending', payment_status='Success')
        db.session.add(order)
        db.session.flush()
        oi = OrderItem(order_id=order.id, product_id=product.id, quantity=2, unit_price=100.0)
        db.session.add(oi)
        db.session.commit()
        order_id = order.id

    # login as trader
    r = client.get('/auth/login')
    token = re.search(rb'name="csrf_token".*?value="([^"]+)"', r.data).group(1).decode()
    resp = client.post('/auth/login', data={'email': 'traderx@example.com', 'password': 'Trader123', 'csrf_token': token})
    assert resp.status_code in (302,303)

    # get order page to extract csrf
    r = client.get(f'/orders/{order_id}')
    token = re.search(rb'name="csrf_token".*?value="([^"]+)"', r.data).group(1).decode()

    # confirm order
    resp = client.post(f'/orders/{order_id}/confirm', data={'csrf_token': token})
    assert resp.status_code in (302,303)

    with app.app_context():
        o = Order.query.get(order_id)
        assert o.status == 'Confirmed'
        assert o.invoice is not None
        inv = o.invoice
        assert inv.subtotal == 200.0
        assert round(inv.gst_amount,2) == round(200.0 * 0.05,2)
        assert inv.delivery_charges == 50.0
        assert round(inv.total,2) == round(200.0 + inv.gst_amount + 50.0,2)


def test_invoice_pdf_download(client, app):
    # reuse previous fixtures by creating a confirmed order + invoice quickly
    with app.app_context():
        farmer = User.query.filter_by(role='farmer').first()
        if not farmer:
            farmer = User(name='F', email='f@example.com', role='farmer')
            farmer.set_password('x')
            db.session.add(farmer)
            db.session.commit()
        trader = User(name='T', email='t@example.com', role='trader')
        trader.set_password('t')
        db.session.add(trader)
        db.session.commit()
        trader_email = trader.email
        trader_password = 't'
        product = Product.query.filter_by(name='TestProd').first()
        if not product:
            product = Product(name='TestProd', category='Veg', price=100.0, quantity_available=100, farmer_id=farmer.id)
            db.session.add(product)
            db.session.commit()

        order = Order(trader_id=trader.id, total_amount=100.0, status='Confirmed', payment_status='Success')
        db.session.add(order)
        db.session.flush()
        oi = OrderItem(order_id=order.id, product_id=product.id, quantity=1, unit_price=100.0)
        db.session.add(oi)
        db.session.commit()
        # create invoice
        from agromart.orders.routes import _create_invoice_for_order
        _create_invoice_for_order(order)
        invoice_id = order.invoice.id
        order_id = order.id

    # login as trader
    r = client.get('/auth/login')
    token = re.search(rb'name="csrf_token".*?value="([^"]+)"', r.data).group(1).decode()
    resp = client.post('/auth/login', data={'email': trader_email, 'password': trader_password, 'csrf_token': token}, follow_redirects=True)
    assert resp.status_code in (200, 302, 303)

    # sanity-check access to protected order detail page
    r_check = client.get(f'/orders/{order_id}')
    assert r_check.status_code == 200

    # Invoice is displayed on its own page — verify invoice view shows GST and invoice details
    r_invoice = client.get(f'/orders/{order_id}/invoice')
    assert r_invoice.status_code == 200
    assert b'GST' in r_invoice.data
    # The GST amount should appear when an invoice exists
    assert bytes(f"₹{order.invoice.gst_amount:.2f}", 'utf-8') in r_invoice.data
    # Invoice should show Final Payable and bill number
    assert b'Final Payable' in r_invoice.data
    assert bytes(order.invoice.bill_number, 'utf-8') in r_invoice.data
    # The large "AgroMart Invoice" header should NOT be present on the HTML invoice page (it's only shown on the PDF)
    assert b'AgroMart Invoice' not in r_invoice.data

    # download pdf
    resp = client.get(f'/orders/{order_id}/invoice/download')
    if resp.status_code != 200:
        print('Download redirect headers:', resp.headers)
    assert resp.status_code == 200
    assert resp.headers.get('Content-Type') == 'application/pdf'
    assert b'%PDF' in resp.data[:5] or len(resp.data) > 100  # heuristic
    # Invoice PDF should include the bill number and total amount (even in fallback PDF)
    assert bytes(order.invoice.bill_number, 'utf-8') in resp.data
    assert bytes(f"₹{order.invoice.total:.2f}", 'utf-8') in resp.data
    # The PDF should include the prominent 'AgroMart Invoice' header which is hidden from the HTML view
    assert b'AgroMart Invoice' in resp.data


def test_admin_orders_shows_invoice_amount(client, app):
    # Create a confirmed order with invoice and verify admin orders page shows invoice total
    with app.app_context():
        admin = User.query.filter_by(email='admin@gmail.com').first()
        if not admin:
            admin = User(name='Admin', email='admin@gmail.com', role='admin')
            db.session.add(admin)
        # Ensure admin has known password for tests
        admin.set_password('Admin1234')
        db.session.add(admin)
        db.session.commit()

        farmer = User.query.filter_by(role='farmer').first()
        if not farmer:
            farmer = User(name='FarmerA', email='farmera@example.com', role='farmer')
            farmer.set_password('Farmer123')
            db.session.add(farmer)
            db.session.commit()

        trader = User(name='TraderAdminTest', email='tadmin@example.com', role='trader')
        trader.set_password('Trader1234')
        db.session.add(trader)
        db.session.commit()

        product = Product.query.filter_by(name='TestProd').first()
        if not product:
            product = Product(name='TestProd', category='Veg', price=100.0, quantity_available=100, farmer_id=farmer.id)
            db.session.add(product)
            db.session.commit()

        order = Order(trader_id=trader.id, total_amount=120.0, status='Confirmed', payment_status='Success')
        db.session.add(order)
        db.session.flush()
        oi = OrderItem(order_id=order.id, product_id=product.id, quantity=1, unit_price=120.0)
        db.session.add(oi)
        db.session.commit()
        from agromart.orders.routes import _create_invoice_for_order
        _create_invoice_for_order(order)
        invoice_total = order.invoice.total

    # login as admin
    r = client.get('/auth/login')
    token = re.search(rb'name="csrf_token".*?value="([^"]+)"', r.data).group(1).decode()
    resp = client.post('/auth/login', data={'email': 'admin@gmail.com', 'password': 'Admin1234', 'csrf_token': token}, follow_redirects=True)
    assert resp.status_code in (200, 302, 303)

    r = client.get('/admin/orders')
    assert r.status_code == 200
    assert bytes(f"₹{invoice_total:.2f}", 'utf-8') in r.data


def test_admin_orders_shows_invoice_row(client, app):
    # Create a confirmed order with invoice and verify the order row shows bill number and invoice total
    with app.app_context():
        # Ensure admin exists and has a known password for this test
        admin = User.query.filter_by(email='admin@gmail.com').first()
        if not admin:
            admin = User(name='Admin', email='admin@gmail.com', role='admin')
            db.session.add(admin)
        admin.set_password('Admin1234')
        db.session.add(admin)
        db.session.commit()

        trader = User(name='InvTrader', email='invtrader@example.com', role='trader')
        trader.set_password('Trader123')
        db.session.add(trader)
        db.session.flush()

        farmer = User.query.filter_by(role='farmer').first()
        if not farmer:
            farmer = User(name='FarmerB', email='farmerb@example.com', role='farmer')
            db.session.add(farmer)
        # Ensure farmer has known password
        farmer.set_password('Farmer123')
        db.session.add(farmer)
        db.session.commit()

        product = Product.query.filter_by(name='TestProd').first()
        if not product:
            product = Product(name='TestProd', category='Veg', price=100.0, quantity_available=100, farmer_id=farmer.id)
            db.session.add(product)
            db.session.commit()

        order = Order(trader_id=trader.id, total_amount=150.0, status='Confirmed', payment_status='Success')
        db.session.add(order)
        db.session.flush()
        oi = OrderItem(order_id=order.id, product_id=product.id, quantity=1, unit_price=150.0)
        db.session.add(oi)
        db.session.commit()
        from agromart.orders.routes import _create_invoice_for_order
        inv = _create_invoice_for_order(order)
        bill_no = inv.bill_number
        total = inv.total

    # login as admin
    r = client.get('/auth/login')
    token = re.search(rb'name="csrf_token".*?value="([^"]+)"', r.data).group(1).decode()
    resp = client.post('/auth/login', data={'email': 'admin@gmail.com', 'password': 'Admin1234', 'csrf_token': token}, follow_redirects=True)
    assert resp.status_code in (200, 302, 303)

    r = client.get('/admin/orders')
    assert r.status_code == 200
    # Bill number should appear in the consolidated orders table
    assert bytes(bill_no, 'utf-8') in r.data
    assert bytes(f"₹{total:.2f}", 'utf-8') in r.data


def test_trader_orders_shows_invoice_total(client, app):
    # Create a confirmed order with invoice and verify trader orders page shows invoice total
    with app.app_context():
        trader = User(name='TOrders', email='torders@example.com', role='trader')
        trader.set_password('Trader123')
        db.session.add(trader)
        db.session.flush()

        farmer = User.query.filter_by(role='farmer').first()
        if not farmer:
            farmer = User(name='FarmerC', email='farmerc@example.com', role='farmer')
            farmer.set_password('Farmer123')
            db.session.add(farmer)
            db.session.commit()

        product = Product.query.filter_by(name='TestProd').first()
        if not product:
            product = Product(name='TestProd', category='Veg', price=100.0, quantity_available=100, farmer_id=farmer.id)
            db.session.add(product)
            db.session.commit()

        order = Order(trader_id=trader.id, total_amount=180.0, status='Confirmed', payment_status='Success')
        db.session.add(order)
        db.session.flush()
        oi = OrderItem(order_id=order.id, product_id=product.id, quantity=1, unit_price=180.0)
        db.session.add(oi)
        db.session.commit()
        from agromart.orders.routes import _create_invoice_for_order
        inv = _create_invoice_for_order(order)
        invoice_total = inv.total
        bill_no = inv.bill_number

    # login as trader
    r = client.get('/auth/login')
    token = re.search(rb'name=\"csrf_token\".*?value=\"([^\"]+)\"', r.data).group(1).decode()
    resp = client.post('/auth/login', data={'email': 'torders@example.com', 'password': 'Trader123', 'csrf_token': token}, follow_redirects=True)
    assert resp.status_code in (200, 302, 303)

    r = client.get('/trader/orders')
    assert r.status_code == 200
    assert bytes(f"₹{invoice_total:.2f}", 'utf-8') in r.data
    # Bill number should appear as plain text (no hyperlink)
    assert bytes(bill_no, 'utf-8') in r.data
    # 'View Bill' action should be present and link to the invoice view
    assert b'View Bill' in r.data
    assert bytes(f'href="/orders/{inv.order_id}/invoice"', 'utf-8') in r.data



