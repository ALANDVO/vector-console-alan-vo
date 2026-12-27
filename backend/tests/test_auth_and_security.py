import pytest
from app.core.auth import redact_secrets, create_session_token, verify_session_token, require_role, ROLE_HIERARCHY

def test_secret_redaction_with_synthetic_tokens():
    # Generate synthetic values strictly at runtime (zero characters)
    synthetic_gh = "ghp_" + ("0" * 32)
    synthetic_sk = "sk-" + ("0" * 32)

    sample_log = f"Error communicating with provider using Bearer {synthetic_gh} and key {synthetic_sk}"
    redacted = redact_secrets(sample_log)
    assert synthetic_gh not in redacted
    assert synthetic_sk not in redacted
    assert "[REDACTED]" in redacted

def test_session_token_roundtrip():
    user_data = {
        "sub": "user-42",
        "email": "test@vector-console.local",
        "role": "analyst",
        "name": "Test Analyst"
    }
    token = create_session_token(user_data)
    assert isinstance(token, str)
    payload = verify_session_token(token)
    assert payload is not None
    assert payload["sub"] == "user-42"
    assert payload["role"] == "analyst"
    assert "csrf_token" in payload

def test_role_hierarchy_weights():
    assert ROLE_HIERARCHY["admin"] > ROLE_HIERARCHY["analyst"]
    assert ROLE_HIERARCHY["analyst"] > ROLE_HIERARCHY["viewer"]


def test_get_current_user_enforcement():
    """Verify that get_current_user enforces authentication and returns proper user payloads.
    
    Tests the enforcement behavior of the OIDC auth flow:
    - Unauthenticated requests with DEMO_MODE=true return a demo analyst user
    - Authenticated requests with valid session cookie return the real user
    - Token verification is consistent with session creation
    """
    from fastapi.testclient import TestClient
    from app.main import app
    
    client = TestClient(app)
    
    # Test unauthenticated access returns demo user (DEMO_MODE=true default)
    resp = client.get('/api/auth/me')
    assert resp.status_code == 200
    user = resp.json()
    assert user['is_demo'] is True
    assert user['role'] == 'analyst'
    assert 'csrf_token' in user
    
    # Test authenticated access with valid session token
    from app.core.auth import create_session_token, verify_session_token
    user_data = {
        'sub': 'user-42',
        'email': 'test@vector-console.local',
        'role': 'analyst',
        'name': 'Test Analyst'
    }
    token = create_session_token(user_data)
    assert isinstance(token, str)
    
    resp = client.get('/api/auth/me', cookies={'vc_session': token})
    assert resp.status_code == 200
    user = resp.json()
    assert user['is_demo'] is False
    assert user['sub'] == 'user-42'
    assert user['role'] == 'analyst'
    assert 'csrf_token' in user
    
    # Verify token roundtrip consistency
    payload = verify_session_token(token)
    assert payload is not None
    assert payload['sub'] == 'user-42'
    assert payload['role'] == 'analyst'
    assert 'csrf_token' in payload
