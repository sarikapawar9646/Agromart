import os
import re
import pytest
from agromart import create_app
from agromart.extentions import db


class TestConfig:
    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = 'test'
    WTF_CSRF_ENABLED = True
    UPLOAD_FOLDER = os.path.join(os.getcwd(), 'test_uploads')


def get_csrf_token(data_bytes):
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
