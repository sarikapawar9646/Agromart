#!/usr/bin/env python
"""Script to add an admin user to the database"""

import sys
from agromart import create_app, db
from agromart.models import User

def add_admin_user(email, password, name=None):
    """Add an admin user to the database"""
    app = create_app()
    
    with app.app_context():
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            print(f"Error: User with email '{email}' already exists")
            return False
        
        # Create new admin user
        user = User(
            name=name or email.split('@')[0],
            email=email,
            role='admin',
            is_active=True,
            is_approved=True
        )
        user.set_password(password)
        
        try:
            db.session.add(user)
            db.session.commit()
            print(f"✓ Admin user added successfully!")
            print(f"  Email: {email}")
            print(f"  Password: {password}")
            return True
        except Exception as e:
            db.session.rollback()
            print(f"Error adding admin user: {e}")
            return False

if __name__ == "__main__":
    email = "admin12@gmail.com"
    password = "admin123"
    name = "Admin"
    
    success = add_admin_user(email, password, name)
    sys.exit(0 if success else 1)
