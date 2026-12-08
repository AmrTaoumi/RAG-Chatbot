import time
import uuid

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

from auth import key_id

TEST_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
TEST_KID = key_id(TEST_KEY.public_key())


def make_token(sub="user-1", expires_in=900, key=TEST_KEY, algorithm="RS256", kid=TEST_KID, drop=None):
    now = int(time.time())
    payload = {"sub": sub, "iat": now, "exp": now + expires_in, "jti": str(uuid.uuid4())}
    if drop:
        del payload[drop]
    headers = {"kid": kid} if kid else {}
    return jwt.encode(payload, key, algorithm=algorithm, headers=headers)


def bearer(token):
    return {"Authorization": f"Bearer {token}"}
