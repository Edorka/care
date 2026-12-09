import os
from urllib.parse import urlparse

DEVELOPMENT_ORIGIN = "http://localhost:1234"
DEVELOPMENT = "development"
PRODUCTION = "production"
LOCAL_HOSTS = ("localhost", "127.0.0.1", "0.0.0.0")


def production_origin_from_env() -> str:
    origin = os.environ.get("CARE_FRONTEND_ORIGIN", "").strip()
    parsed = urlparse(origin)
    if not origin or parsed.scheme != "https" or parsed.hostname in LOCAL_HOSTS:
        raise RuntimeError("CARE_FRONTEND_ORIGIN must be an https, non-local, explicit origin in production")
    return origin


def allowed_origin_from_env() -> str:
    environment = os.environ.get("CARE_ENV", DEVELOPMENT)
    if environment == DEVELOPMENT:
        return DEVELOPMENT_ORIGIN
    if environment == PRODUCTION:
        return production_origin_from_env()
    raise RuntimeError("CARE_ENV must be development or production")
