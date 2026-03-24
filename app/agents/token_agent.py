import json
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging


logger = logging.getLogger(__name__)


def _tokens_file_path() -> Path:
    """
    Resolve the tokens.json path relative to the project root.
    Assumes this file lives in app/agents/token_agent.py and tokens.json is in data/tokens.json.
    """
    # .../app/agents/token_agent.py -> project root -> data/tokens.json
    return Path(__file__).resolve().parents[2] / "data" / "tokens.json"


def token_agent(user_id: str = "user_123") -> List[Dict[str, Any]]:
    """
    Simple helper to fetch stored payment tokens for a user from data/tokens.json.

    This is a dummy implementation meant for demos:
    - user_id is a simple identifier (e.g. \"user_123\")
    - Returns a list of token dicts with keys: token_id, last4, brand, exp_month, exp_year, created_at, is_default
    """
    logger.info("LLM action: get_tokens user_id=%s", user_id)
    path = _tokens_file_path()
    if not path.exists():
        return []

    try:
        data = json.loads(path.read_text())
    except Exception:
        return []

    users = data.get("users", [])
    for user in users:
        if user.get("user_id") == user_id:
            tokens = user.get("tokens", []) or []
            logger.info("LLM action: get_tokens count=%d user_id=%s", len(tokens), user_id)
            return tokens

    logger.info("LLM action: get_tokens no_user user_id=%s", user_id)
    return []


def get_token_by_id(token_id: str) -> Optional[Dict[str, Any]]:
    """Find a token by token_id across all users in data/tokens.json. Returns the token dict or None."""
    logger.info("LLM action: resolve_token token_id=%s", token_id)
    path = _tokens_file_path()
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text())
    except Exception:
        return None
    for user in data.get("users", []):
        for t in user.get("tokens", []) or []:
            if t.get("token_id") == token_id:
                logger.info("LLM action: resolve_token found token_id=%s brand=%s last4=%s", token_id, t.get("brand"), t.get("last4"))
                return dict(t)
    logger.info("LLM action: resolve_token not_found token_id=%s", token_id)
    return None

