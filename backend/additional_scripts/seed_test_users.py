"""Create 20 test users with age, gender and avatar"""

import os
import sys
import random

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BACKEND_DIR)
sys.path.insert(0, BACKEND_DIR)

from app import create_app, db, bcrypt
from app.models import User


AVATARS = [
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_1.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_2.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_3.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_4.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_5.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_6.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_7.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_8.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_9.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_10.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_11.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_12.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_13.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_14.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_15.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_16.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_17.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_18.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_19.png",
    "https://cdn.jsdelivr.net/gh/alohe/avatars/png/upstream_20.png",
]

GENDERS = ["male", "female", "other"]


app = create_app()
credentials = []

with app.app_context():

    for i in range(1, 21):

        username = f"Test User {i}"
        email = f"testuser{i}@gmail.com"
        password = f"testuser{i}@123"

        age = random.randint(18, 40)
        gender = random.choice(GENDERS)
        avatar = AVATARS[i - 1]

        existing = User.query.filter_by(email=email).first()

        if existing:
            print(f"Skip (exists): {email}")
            credentials.append((username, email, password))
            continue

        user = User(
            username=username,
            email=email,
            password_hash=bcrypt.generate_password_hash(password).decode("utf-8"),
            age=age,
            gender=gender,
            avatar_url=avatar,
        )

        db.session.add(user)

        credentials.append((username, email, password))

    db.session.commit()

    print("Created 20 test users.\n")


# Save credentials
out_path = os.path.join(BACKEND_DIR, "test_users_credentials.txt")

with open(out_path, "w") as f:

    f.write("Test users – username, email, password\n")
    f.write("=" * 60 + "\n")

    for username, email, password in credentials:

        line = f"{username}  |  {email}  |  {password}\n"

        print(line.strip())
        f.write(line)

print(f"\nSaved to {out_path}")