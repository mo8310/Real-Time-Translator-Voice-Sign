import os
from urllib.parse import quote_plus
from pymongo import MongoClient
from pymongo.errors import PyMongoError

# MongoDB connection string (replace "URL" with a real MongoDB URI to enable accounts)
MONGO_URI = os.environ.get("MONGO_URI", "URL")
user = quote_plus("PASSWORD")

_configured = MONGO_URI not in ("", "URL")
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000) if _configured else None
db = client["login_info"] if client else None
col = db["login0"] if db else None


def validate(email, password):
    if not col or not email or not password:
        return False
    try:
        data = col.find_one({"email": email, "password": password})
        return bool(data)
    except PyMongoError:
        return False


def insert(name, email, password, disability, role, dob, slink, glink, llink, bio, gender):
    if not col:
        return False
    if name and check(email) and password and disability and role:
        query = {
            "name": name,
            "email": email,
            "password": password,
            "disability": disability,
            "role": role,
            "dob": dob,
            "slink": slink,
            "glink": glink,
            "llink": llink,
            "bio": bio,
            "gender": gender,
        }
        try:
            col.insert_one(query)
            return True
        except PyMongoError:
            return False
    return False


def update(name, email, disability, role, dob, slink, llink, glink, bio, gender):
    if not col or not name or not email:
        return False
    if not check(email):
        try:
            col.update_many(
                {"email": email},
                {
                    "$set": {
                        "name": name,
                        "disability": disability,
                        "role": role,
                        "dob": dob,
                        "slink": slink,
                        "glink": glink,
                        "llink": llink,
                        "bio": bio,
                        "gender": gender,
                    }
                },
            )
            return True
        except PyMongoError:
            return False
    return False


def updatepwd(email, password):
    if not col or not password or not email:
        return False
    if not check(email):
        try:
            col.update_many({"email": email}, {"$set": {"password": password}})
            return True
        except PyMongoError:
            return False
    return False


def check(email):
    if not col or not email:
        return False
    try:
        data = col.find_one({"email": email})
        return data is None
    except PyMongoError:
        return False


def show(email):
    if not col or not email:
        return None
    try:
        return col.find_one({"email": email}, {"_id": 0})
    except PyMongoError:
        return None
