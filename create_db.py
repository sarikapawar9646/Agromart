from agromart import create_app
from agromart.extentions import db
from agromart.models import User, Product

app = create_app()

with app.app_context():
    db.drop_all()
    db.create_all()

    # Create admin
    admin = User(
        name="Admin",
        email="admin@gmail.com",
        role="admin",
        phone="0000000000",
        address="HQ",
    )
    admin.set_password("Admin123")

    farmer = User(
        name="Farmer One",
        email="farmer1@agromart.com",
        role="farmer",
        phone="1111111111",
        address="Village A",
        village='Village A',
        taluka='North Taluka',
        district='Solapur',
        is_active=True,
        is_approved=True
    )
    farmer.set_password("farmer123")

    trader = User(
        name="Trader One",
        email="trader1@agromart.com",
        role="trader",
        phone="2222222222",
        address="Town B",
    )
    trader.set_password("trader123")

    db.session.add_all([admin, farmer, trader])
    db.session.commit()

    # Sample products
    p1 = Product(
        name="Fresh Tomatoes",
        description="Red, organic tomatoes.",
        category="Vegetables",
        price=30.0,
        quantity_available=100,
        farmer_id=farmer.id,
    )
    p2 = Product(
        name="Basmati Rice",
        description="Premium quality basmati rice.",
        category="Grains",
        price=80.0,
        quantity_available=50,
        farmer_id=farmer.id,
    )

    db.session.add_all([p1, p2])
    db.session.commit()

    print("Database initialized with sample data.")