from agromart import create_app
from agromart.extentions import db
from agromart.models import Order, OrderItem, Transaction


def main():
    app = create_app()
    with app.app_context():
        oi_before = OrderItem.query.count()
        tx_before = Transaction.query.count()
        o_before = Order.query.count()
        print(f"Counts before: orders={o_before}, order_items={oi_before}, transactions={tx_before}")

        # Delete order items, transactions, then orders
        OrderItem.query.delete()
        Transaction.query.delete()
        Order.query.delete()
        db.session.commit()

        oi_after = OrderItem.query.count()
        tx_after = Transaction.query.count()
        o_after = Order.query.count()
        print(f"Counts after: orders={o_after}, order_items={oi_after}, transactions={tx_after}")


if __name__ == "__main__":
    main()
