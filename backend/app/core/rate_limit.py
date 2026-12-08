from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

from backend.app.core.config import settings


def get_client_ip(request: Request) -> str:
    # Behind Caddy, request.client.host is Caddy's container IP, the same for every visitor.
    # Caddy writes the real visitor IP into X-Forwarded-For and replaces any value the client
    # sent, so the first entry can be trusted (the api container has no public port).
    forwarded_for = request.headers.get("X-Forwarded-For")
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    # Local runs without Caddy: use the direct connection IP
    return get_remote_address(request)


limiter = Limiter(key_func=get_client_ip, enabled=settings.RATE_LIMIT_ENABLED)

# Applied with @limiter.limit(API_RATE_LIMIT) on each endpoint. slowapi's default_limits +
# SlowAPIMiddleware do not work here: FastAPI >= 0.142 nests included routers, the middleware
# cannot find the route handler, and it silently skips the limit.
API_RATE_LIMIT = settings.RATE_LIMIT_DEFAULT
