"""JWT authentication middleware."""

from typing import Optional
from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
import structlog
import uuid

from ai_os.core.context import set_current_context, clear_context
from ai_os.core.exceptions import SessionError

logger = structlog.get_logger()

# JWT configuration
SECRET_KEY = "your-secret-key-here"  # In production, load from environment/secrets
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

security = HTTPBearer()


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:
    """Extract and validate JWT token."""
    try:
        payload = jwt.decode(credentials.credentials, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(
                status_code=401,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=401,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


class AuthMiddleware:
    """JWT authentication middleware."""
    
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Skip auth for public endpoints
        path = scope.get("path", "")
        if path in ["/health", "/docs", "/redoc", "/openapi.json"]:
            await self.app(scope, receive, send)
            return

        # Extract token from headers
        headers = dict(scope.get("headers", []))
        auth_header = headers.get(b"authorization", b"").decode()
        
        if not auth_header.startswith("Bearer "):
            # For now, allow unauthenticated access in development
            # In production, this should return 401
            await self.app(scope, receive, send)
            return

        token = auth_header[7:]  # Remove "Bearer " prefix
        
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            user_id = payload.get("sub")
            session_id = payload.get("session_id", str(uuid.uuid4()))
            
            # Set context for downstream components
            from ai_os.core.context import RequestContext
            ctx = RequestContext(
                user_id=user_id,
                session_id=session_id,
                correlation_id=str(uuid.uuid4()),
                request_id=str(uuid.uuid4()),
                client_ip=None  # Would be extracted from request in real implementation
            )
            set_current_context(ctx)
            
        except JWTError:
            # In development, we'll allow access but log the issue
            # In production, this should return 401
            pass
        
        await self.app(scope, receive, send)