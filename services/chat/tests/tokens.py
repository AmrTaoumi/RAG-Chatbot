import time

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

TEST_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def make_token(sub="user-1", expires_in=900, key=TEST_KEY, algorithm="RS256"):
    now = int(time.time())
    payload = {"sub": sub, "iat": now, "exp": now + expires_in}
    return jwt.encode(payload, key, algorithm=algorithm)


def bearer(token):
    return {"Authorization": f"Bearer {token}"}
