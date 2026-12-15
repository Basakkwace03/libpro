from jose import jwt
from datetime import datetime, timedelta


SECRET_KEY = "library_pro_secret"

ALGORITHM = "HS256"


def create_token(data):

    payload = data.copy()

    expire = datetime.utcnow() + timedelta(
        minutes=60
    )

    payload["exp"] = expire

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM
    )
