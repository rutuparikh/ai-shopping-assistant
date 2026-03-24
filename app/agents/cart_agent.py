import threading
from typing import Dict, List, Any, Optional
import logging

_lock = threading.Lock()
_carts: Dict[str, List[Dict[str, Any]]] = {}
logger = logging.getLogger(__name__)


def create_cart(session_id: str) -> None:
    """Create an empty cart for a session if it doesn't exist."""
    logger.info("LLM action: create_cart session_id=%s", session_id)
    with _lock:
        if session_id not in _carts:
            _carts[session_id] = []


def add_item(session_id: str, item: Dict[str, Any]) -> None:
    """Add an item dict to the session cart."""
    logger.info("LLM action: add_item session_id=%s item=%s", session_id, item)
    with _lock:
        if session_id not in _carts:
            _carts[session_id] = []
        _carts[session_id].append(item)


def get_cart(session_id: str) -> List[Dict[str, Any]]:
    """Return a shallow copy of the cart for the session."""
    logger.info("LLM action: get_cart session_id=%s", session_id)
    with _lock:
        return list(_carts.get(session_id, []))


def clear_cart(session_id: str) -> None:
    """Clear the cart for the session."""
    logger.info("LLM action: clear_cart session_id=%s", session_id)
    with _lock:
        _carts.pop(session_id, None)


def all_carts() -> Dict[str, List[Dict[str, Any]]]:
    """Return a copy of all carts (for debugging)."""
    with _lock:
        return {k: list(v) for k, v in _carts.items()}


def cart_agent(action: str, session_id: str, item: Optional[Dict[str, Any]] = None, product_name: Optional[str] = None) -> Any:
    """
    Generic cart agent entrypoint for LLM tool calls.

    action: one of 'create', 'add', 'get', 'clear', 'checkout'
    item: optional dict with item details for 'add' (e.g., {"name": "...", "price": 99.99})
    product_name: optional product name string for 'add' if full item dict not provided
    """
    action = (action or "").lower()
    logger.info(
        "LLM action: cart_agent action=%s session_id=%s item=%s product_name=%s",
        action,
        session_id,
        item,
        product_name,
    )
    if action == "create":
        create_cart(session_id)
        return {"status": "created", "session_id": session_id}

    if action == "add":
        # Allow either full item dict or product_name string
        if not item and not product_name:
            raise ValueError("Missing item or product_name for add action")
        
        # If product_name provided but not full item, create minimal item
        if not item and product_name:
            item = {"name": product_name, "quantity": 1}
        
        add_item(session_id, item)
        return {"status": "added", "item": item}

    if action == "get":
        return get_cart(session_id)

    if action == "clear":
        clear_cart(session_id)
        return {"status": "cleared", "session_id": session_id}

    if action == "checkout":
        cart = get_cart(session_id)
        total_items = sum(it.get("quantity", 1) for it in cart)
        summary = {"total_items": total_items, "items": cart}
        clear_cart(session_id)
        return {"status": "checked_out", "summary": summary}

    raise ValueError(f"Unknown action: {action}")
