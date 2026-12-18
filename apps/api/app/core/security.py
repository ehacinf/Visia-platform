from datetime import datetime, timedelta, timezone
import hashlib
import secrets
import jwt
from pwdlib import PasswordHash
from app.core.config import settings

password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"

def hash_password(value: str) -> str:
    return password_hash.hash(value)

def verify_password(value: str, hashed: str) -> bool:
    return password_hash.verify(value, hashed)

def create_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": user_id, "iat": now, "exp": now + timedelta(minutes=settings.access_token_minutes)}
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)

def decode_token(token: str) -> str:
    return str(jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])["sub"])


DEVICE_KEY_PREFIX = "vdk_"

def generate_device_key() -> str:
    """Clave aleatoria de 256 bits para un dispositivo Edge."""
    return DEVICE_KEY_PREFIX + secrets.token_urlsafe(32)

def hash_device_key(value: str) -> str:
    """SHA-256 determinista: permite buscar la credencial por índice. Las claves emitidas tienen 256 bits de entropía, por lo que no requieren un hash lento."""
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def device_key_hint(value: str) -> str:
    """Últimos caracteres visibles para identificar la credencial sin revelarla."""
    return "…" + value[-4:]
