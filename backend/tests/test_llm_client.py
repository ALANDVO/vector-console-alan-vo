"""LLM client tests for multi-provider advisory functionality."""
import pytest
from app.core.auth import redact_secrets
from app.models.diagram import AdvisoryRequest, DiagramSpec, CloudZoneSpec, DiagramType
from app.services.llm_client import LLMClient
import asyncio


def test_llm_offline_fallback_no_api_key():
    """Verify LLM advisory returns deterministic offline note when no API key is configured."""
    # No API key configured - should return offline advisory
    req = AdvisoryRequest(query="Test design advice for a cloud architecture diagram", provider="openai", model="gpt-4o-mini")
    result = asyncio.run(LLMClient.generate_advisory(req))

    assert result.advisory is True
    assert result.provider == "openai"
    assert result.model == "gpt-4o-mini"
    assert result.error is None
    assert "[Deterministic Advisory Note" in result.content
    assert "LLM_API_KEY not configured" in result.content
    # Verify grounding evidence is included (empty when no diagram_spec)
    assert isinstance(result.grounded_evidence, dict)


def test_llm_offline_fallback_redacts_secrets():
    """Verify that redact_secrets works correctly for LLM error messages."""
    sample_log = "Error: api_key=sk-abc123def456ghi789jkl012 and Bearer ghp_synthetic_token"
    redacted = redact_secrets(sample_log)
    assert "sk-" not in redacted
    assert "[REDACTED]" in redacted
    assert "ghp_" not in redacted


def test_llm_offline_fallback_with_custom_provider():
    """Verify offline mode works regardless of provider specified."""
    for provider in ("openai", "anthropic", "gemini", "ollama"):
        req = AdvisoryRequest(query="test query", provider=provider, model="test-model")
        result = asyncio.run(LLMClient.generate_advisory(req))
        assert result.advisory is True
        assert result.error is None
        assert "[Deterministic Advisory Note" in result.content


def test_llm_with_diagram_spec_has_grounding():
    """Verify that providing a diagram_spec populates grounding evidence."""
    spec = DiagramSpec(
        title="Test Diagram",
        diagram_type=DiagramType.ARCHITECTURE_CLOUD,
        description="A test cloud architecture",
        zones=[CloudZoneSpec(id="z1", tier="subscription", name="Sub")],
        nodes=[],  # empty nodes is fine
    )
    req = AdvisoryRequest(
        query="Give me design advice",
        provider="openai",
        model="gpt-4o-mini",
        diagram_spec=spec,
    )
    result = asyncio.run(LLMClient.generate_advisory(req))

    assert result.advisory is True
    assert result.grounded_evidence["diagram_type"] == "architecture_cloud"
    assert result.grounded_evidence["zone_count"] == 1
    assert "title" in result.grounded_evidence
