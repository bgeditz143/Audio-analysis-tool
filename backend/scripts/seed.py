"""Create indexes and seed an admin + sample MR user in MongoDB.

Run: python -m scripts.seed
"""
from app.db import mongo
from app.models import new_user, Role
from app.core.security import hash_password


def main():
    mongo.ensure_indexes()
    users = mongo.users()
    if users.find_one({"email": "admin@brenin.co"}):
        print("Users already exist.")
        return
    users.insert_many([
        new_user(email="admin@brenin.co", full_name="Admin",
                 hashed_password=hash_password("admin123"), role=Role.ADMIN),
        new_user(email="mr@brenin.co", full_name="Rahul (MR)",
                 hashed_password=hash_password("mr123"), role=Role.MR),
    ])
    print("Seeded admin@brenin.co / admin123 and mr@brenin.co / mr123")


if __name__ == "__main__":
    main()
