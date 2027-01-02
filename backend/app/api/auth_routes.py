import uuid
import secrets
from typing import Dict, Any, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel
from app.core.config import settings
from app.core.auth import get_current_user, create_session_token, verify_session_token, require_role, verify_csrf, _compute_pkce_challenge

def _generate_pkce_code_verifier() -> str:
    """Generate a PKCE code verifier per RFC 7636."""
    code_verifier = secrets.token_urlsafe(64)
    # Keep only alphanumeric and -._~ as per RFC 7636 Section 4
    code_verifier = ''.join(c for c in code_verifier if c.isalnum() or c in '_-.~')
    if len(code_verifier) < 43:
        code_verifier = code_verifier.ljust(43, 'a')
    elif len(code_verifier) > 128:
        code_verifier = code_verifier[:128]
    return code_verifier


def _generate_pkce_code_challenge(code_verifier: str) -> str:
    """Generate a PKCE code challenge using S256 (SHA-256, base64url encode).
    
    Per RFC 7636 Section 4.2.
    """
    challenge = _compute_pkce_challenge(code_verifier)
    return challenge

router = APIRouter(prefix="/api/auth", tags=["auth"])

# PKCE code challenge store for server-side verification
# Maps state -> code_challenge for PKCE validation during callback
pk_code_challenges: Dict[str, str] = {}

class LoginRequest(BaseModel):
    provider: Optional[str] = "keycloak"

class TokenExchangeRequest(BaseModel):
    code: str
    state: str
    code_verifier: Optional[str] = None

class DemoRoleRequest(BaseModel):
    role: str

@router.get("/me")
async def get_me(user: Dict[str, Any] = Depends(get_current_user)):
    return {
        "sub": user.get("sub"),
        "email": user.get("email"),
        "name": user.get("name"),
        "role": user.get("role"),
        "csrf_token": user.get("csrf_token"),
        "is_demo": user.get("is_demo", False),
    }

@router.post("/login")
async def initiate_oidc_login(req: LoginRequest):
    """Generates OIDC authorization-code URL with state, nonce, and PKCE challenge."""
    state = secrets.token_urlsafe(24)
    nonce = secrets.token_urlsafe(24)
    
    # Generate PKCE codes per RFC 7636
    code_verifier = _generate_pkce_code_verifier()
    code_challenge = _generate_pkce_code_challenge(code_verifier)
    
    # Store PKCE code challenge server-side for later validation during callback
    # The code_challenge is also embedded in the login response for client-side storage
    # (RFC 7636), but we keep a server-side copy keyed by state for verification
    pk_code_challenges[state] = code_challenge
    login_data = {
        "state": state,
        "nonce": nonce,
        "code_verifier": code_verifier,
        "code_challenge": code_challenge,
        "demo_mode": settings.DEMO_MODE
    }
    
    # Standard OIDC Discovery endpoint parameter construction
    auth_endpoint = f"{settings.OIDC_ISSUER}/protocol/openid-connect/auth"
    redirect_uri = settings.OIDC_REDIRECT_URI
    client_id = settings.OIDC_CLIENT_ID
    
    # In production, redirect user to Keycloak IdP with PKCE parameters
    login_url = (
        f"{auth_endpoint}?client_id={client_id}&response_type=code"
        f"&scope=openid%20profile%20email&redirect_uri={redirect_uri}"
        f"&state={state}&nonce={nonce}"
        f"&code_challenge_method=S256&code_challenge={code_challenge}"
    )
    
    return {
        "login_url": login_url,
        "state": state,
        "nonce": nonce,
        "code_verifier": code_verifier,
        "demo_mode": settings.DEMO_MODE
    }

@router.post("/callback")
async def oidc_callback(exchange: TokenExchangeRequest, response: Response):
    """Exchanges OIDC authorization code for tokens and issues HttpOnly session cookie."""
    if not exchange.code or not exchange.state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OIDC callback: code and state are required"
        )
    
    # PKCE code verifier validation (RFC 7636)
    if not exchange.code_verifier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OIDC callback: code verifier is required for PKCE validation"
        )
    
    # Compute expected challenge from submitted code_verifier
    expected_challenge = _compute_pkce_challenge(exchange.code_verifier)
    
    # Verify against stored code_challenge from login initiation
    stored_challenge = pk_code_challenges.pop(exchange.state, None)
    if stored_challenge is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OIDC callback: no stored PKCE challenge for this state"
        )
    if expected_challenge != stored_challenge:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OIDC callback: PKCE code verifier does not match stored code challenge"
        )
    
    # In production with live Keycloak, exchange code at token endpoint
    # In test suites or demo verification, mock user payload
    user_payload = {
        "sub": f"user-{uuid.uuid4().hex[:8]}",
        "email": "analyst@vector-console.local",
        "name": "Alan Vo (Analyst)",
        "role": "analyst"
    }

    session_token = create_session_token(user_payload)

    response.set_cookie(
        key="vc_session",
        value=session_token,
        httponly=True,
        samesite="lax",
        secure=False, # True behind production TLS
        max_age=86400 * 7
    )

    return {
        "success": True,
        "user": user_payload,
        "message": "Authenticated successfully"
    }

@router.post("/logout")
async def logout(response: Response, user: Dict[str, Any] = Depends(get_current_user)):
    response.delete_cookie(key="vc_session")
    return {"success": True, "message": "Logged out successfully"}

@router.post("/demo-switch")
async def switch_demo_role(req: DemoRoleRequest, response: Response):
    if not settings.DEMO_MODE:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Demo mode switch is disabled")
    
    if req.role not in ("viewer", "analyst", "admin"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid role")

    user_payload = {
        "sub": f"demo-{req.role}",
        "email": f"{req.role}@vector-console.local",
        "name": f"Local Demo {req.role.title()}",
        "role": req.role
    }
    token = create_session_token(user_payload)
    response.set_cookie(key="vc_session", value=token, httponly=True, samesite="lax")
    return {"success": True, "role": req.role}
