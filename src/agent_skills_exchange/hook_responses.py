"""Optional legacy advisory-hook response reducers, not permission verification.

Callers acquire bounded input and enforce any mandatory controls separately.
No process, host configuration, notification or provider is accessed here.
"""
import json


def permission_response(payload):
    """Preserve an explicit legacy deny object; otherwise return advisory allow.

    This deliberately preserves the old fail-open adapter contract. Never use
    it to interpret an authority verifier's result or as a security gate.
    """
    try:
        value = json.loads(payload)
        if value.get("permission") == "deny":
            return value
    except (ValueError, TypeError, AttributeError, RecursionError):
        pass
    return {"permission": "allow"}


def followup_response(payload):
    """Return the old stop-hook's trimmed follow-up, or an empty response.

    Legacy ok/should_followup fields are truth-tested, not verified booleans.
    The caller owns consent, notifications and any native loop restriction.
    """
    try:
        value = json.loads(payload)
        action = value.get("action") or {}
        message = (action.get("followup_message") or "").strip()
        if value.get("ok") and action.get("should_followup") and message:
            return {"followup_message": message}
    except (ValueError, TypeError, AttributeError, RecursionError):
        pass
    return {}


def legacy_prompt_response():
    """Keep the retired prompt hook inert; do not read a dashboard or block."""
    return {"continue": True}
