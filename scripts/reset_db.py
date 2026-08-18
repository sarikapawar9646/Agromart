from agromart import create_app
from agromart.extentions import db

app = create_app()
with app.app_context():
    print('Dropping all tables...')
    db.drop_all()
    print('Creating tables...')
    db.create_all()
    print('Reset complete')
