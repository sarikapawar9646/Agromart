import re
import pytest
from agromart import create_app
from agromart.extentions import db
from agromart.models import User

import os

class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = 'test'
    WTF_CSRF_ENABLED = True
    UPLOAD_FOLDER = os.path.join(os.getcwd(), 'test_uploads')



def get_csrf_token(data_bytes):
    # Match CSRF input even if attributes are in different order or split across lines
    m = re.search(rb'name=["\']csrf_token["\'].*?value=["\']([^"\']+)["\']', data_bytes, re.S)
    if m:
        return m.group(1).decode()
    return None


@pytest.fixture
def app():
    app = create_app(config_class=TestConfig)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def test_register_farmer_get_contains_csrf(client):
    r = client.get('/auth/register/farmer')
    assert r.status_code == 200
    assert b'name="csrf_token"' in r.data


def test_register_farmer_invalid_email(client, app):
    r = client.get('/auth/register/farmer')
    token = get_csrf_token(r.data)
    resp = client.post('/auth/register/farmer', data={
        'name': 'Alice',
        'email': 'invalid-email',
        'password': 'Abcd1234',
        'phone': '9999999999',
        'taluka': 'Solapur',
        'csrf_token': token
    })
    # Should not redirect; should show form with error
    assert resp.status_code == 200
    assert b'Please enter a valid email address' in resp.data or b'email' in resp.data.lower()


def test_register_farmer_success(client, app):
    r = client.get('/auth/register/farmer')
    token = get_csrf_token(r.data)
    resp = client.post('/auth/register/farmer', data={
        'name': 'Bob',
        'email': 'bob@example.com',
        'password': 'Abcd1234',
        'confirm': 'Abcd1234',
        'phone': '9999999999',
        'village': 'X',
        'taluka': 'Solapur',
        'district': 'Solapur',
        'csrf_token': token
    })
    # Successful registration should redirect to login (302)
    assert resp.status_code in (302, 303)
    # Check user exists in DB
    with app.app_context():
        u = User.query.filter_by(email='bob@example.com').first()
        assert u is not None
        assert u.is_active
