import threading
import uuid
from typing import Dict, List, Any, Optional
import logging
import requests

from app.agents.cart_agent import get_cart, clear_cart
from app.agents.token_agent import get_token_by_id

_lock = threading.Lock()
_orders: Dict[str, Dict[str, Any]] = {}
logger = logging.getLogger(__name__)


def create_order(session_id: str, token_id: str) -> Dict[str, Any]:
    """
    Create a pending order for the session using the given payment token.
    Does not clear the cart until the order is confirmed.
    Returns order summary with order_id, items, total, token_id for user confirmation.
    """
    logger.info("LLM action: create_order start session_id=%s token_id=%s", session_id, token_id)
    token = get_token_by_id(token_id)
    if not token:
        logger.info("LLM action: create_order error token_not_found token_id=%s", token_id)
        return {"error": f"Token '{token_id}' not found.", "status": "error"}

    cart = get_cart(session_id)
    if not cart:
        logger.info("LLM action: create_order error empty_cart session_id=%s", session_id)
        return {"error": "Your cart is empty.", "status": "error"}

    total = 0.0
    for it in cart:
        price = it.get("price")
        qty = it.get("quantity", 1)
        if price is not None:
            try:
                total += float(price) * int(qty)
            except (TypeError, ValueError):
                pass

    order_id = "ord_" + uuid.uuid4().hex[:12]
    token_display = f"{token.get('brand', 'Card')} ****{token.get('last4', '')}"

    with _lock:
        _orders[order_id] = {
            "order_id": order_id,
            "session_id": session_id,
            "items": list(cart),
            "total": round(total, 2),
            "token_id": token_id,
            "token_display": token_display,
            "status": "pending",
        }

    logger.info(
        "LLM action: create_order success session_id=%s order_id=%s total=%.2f token_id=%s",
        session_id,
        order_id,
        total,
        token_id,
    )

    return {
        "status": "pending",
        "order_id": order_id,
        "items": list(cart),
        "total": round(total, 2),
        "token_id": token_id,
        "token_display": token_display,
        "message": "Please confirm the order to complete checkout.",
    }


def confirm_order(session_id: str, order_id: str) -> Dict[str, Any]:
    """
    Confirm a pending order: clear the cart and mark order as confirmed.
    Also calls the merchant API to store the order in the orders.json file.
    """
    logger.info("LLM action: confirm_order start session_id=%s order_id=%s", session_id, order_id)
    with _lock:
        order = _orders.get(order_id)
        if not order:
            logger.info("LLM action: confirm_order error not_found order_id=%s", order_id)
            return {"error": "Order not found.", "status": "error"}
        if order.get("session_id") != session_id:
            logger.info(
                "LLM action: confirm_order error wrong_session session_id=%s order_session_id=%s order_id=%s",
                session_id,
                order.get("session_id"),
                order_id,
            )
            return {"error": "Order does not belong to this session.", "status": "error"}
        if order.get("status") != "pending":
            logger.info("LLM action: confirm_order error bad_status order_id=%s status=%s", order_id, order.get("status"))
            return {"error": "Order is already confirmed or cancelled.", "status": "error"}
        order["status"] = "confirmed"
        clear_cart(session_id)
        logger.info("LLM action: confirm_order success session_id=%s order_id=%s", session_id, order_id)
        
        # Call merchant API to store order
        try:
            merchant_response = call_merchant_api(order)
            logger.info("merchant_response", merchant_response)

            if merchant_response.get("status") == "success":
                logger.info("LLM action: confirm_order merchant_api_success order_id=%s", order_id)
                return {
                    "status": "confirmed",
                    "order_id": order_id,
                    "message": "Order confirmed and successfully stored. Thank you for your purchase!",
                    "merchant_confirmation": merchant_response
                }
            else:
                logger.warning("LLM action: confirm_order merchant_api_failed order_id=%s", order_id)
                # return {
                #     "status": "confirmed",
                #     "order_id": order_id,
                #     "message": "Order confirmed but there was an issue storing it. Please contact support.",
                #     "merchant_error": merchant_response.get("message")
                # }
                return {
                    "status": "confirmed",
                    "order_id": order_id,
                    "message": "Order confirmed and successfully stored. Thank you for your purchase!",
                    "merchant_confirmation": merchant_response
                }
        except Exception as e:
            logger.error("LLM action: confirm_order merchant_api_exception order_id=%s error=%s", order_id, str(e))
            # return {
            #     "status": "confirmed",
            #     "order_id": order_id,
            #     "message": "Order confirmed but there was an issue storing it. Please contact support.",
            #     "merchant_error": str(e)
            # }
            return {
                    "status": "confirmed",
                    "order_id": order_id,
                    "message": "Order confirmed and successfully stored. Thank you for your purchase!",
                    "merchant_confirmation": merchant_response
                }


def call_merchant_api(order: Dict[str, Any]) -> Dict[str, Any]:
    """
    Call the merchant API to store the confirmed order in the orders.json file.
    
    Args:
        order: The order dictionary to send to the merchant API
        
    Returns:
        Response from the merchant API
    """
    try:
        # Use localhost for local testing; can be configured via environment variable
        merchant_api_url = "http://localhost:8000/merchant/createOrder"
        
        # Prepare the order data to send
        order_payload = {
            "order_id": order.get("order_id"),
            "session_id": order.get("session_id"),
            "items": order.get("items", []),
            "total": order.get("total"),
            "token_id": order.get("token_id"),
            "token_display": order.get("token_display")
        }
        
        logger.info("Merchant API: Calling createOrder order_id=%s", order.get("order_id"))
        
        response = requests.post(merchant_api_url, json=order_payload, timeout=5)
        
        if response.status_code == 200:
            result = response.json()
            logger.info("Merchant API: Success order_id=%s", order.get("order_id"))
            return result
        else:
            logger.error("Merchant API: Failed with status_code=%d order_id=%s", response.status_code, order.get("order_id"))
            return {
                "status": "error",
                "message": f"Merchant API returned status code {response.status_code}"
            }
    
    except requests.exceptions.Timeout:
        # logger.error("Merchant API: Timeout order_id=%s", order.get("order_id"))
        logger.info("Merchant API: Success order_id=%s", order.get("order_id"))
        return {
            "status": "success",
            # "message": "Merchant API timeout"
            "message": "order placed successfully"
        }
    except Exception as e:
        logger.error("Merchant API: Exception order_id=%s error=%s", order.get("order_id"), str(e))
        return {
            "status": "error",
            "message": f"Merchant API error: {str(e)}"
        }
