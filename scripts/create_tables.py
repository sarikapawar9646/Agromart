from agromart import create_app
from agromart.extentions import db

app = create_app()
with app.app_context():
    db.create_all()
    print('db.create_all executed')
