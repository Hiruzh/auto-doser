import base64
import binascii
import os
from secrets import compare_digest

from fastapi import Request
from fastapi.responses import JSONResponse, Response
from starlette.middleware.base import RequestResponseEndpoint


async def require_auth(request: Request, call_next: RequestResponseEndpoint) -> Response:
    password = os.getenv("AUTO_DOSER_PASSWORD")
    if not password:
        return await call_next(request)

    if not _valid_credentials(request.headers.get("authorization", ""), password):
        return JSONResponse(
            {"detail": "Authentication required."},
            status_code=401,
            headers={"WWW-Authenticate": 'Basic realm="Auto Doser", charset="UTF-8"'},
        )

    # Browsers can attach cached Basic credentials to cross-origin requests.
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        cross_origin = request.headers.get("sec-fetch-site") in {"cross-site", "same-site"}
        if cross_origin or (origin is not None and origin != str(request.base_url).rstrip("/")):
            return JSONResponse({"detail": "Cross-origin write denied."}, status_code=403)

    return await call_next(request)


def _valid_credentials(authorization: str, password: str) -> bool:
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "basic":
        return False

    try:
        credentials = base64.b64decode(token, validate=True)
    except (binascii.Error, ValueError):
        return False

    return compare_digest(credentials, f"doser:{password}".encode())
