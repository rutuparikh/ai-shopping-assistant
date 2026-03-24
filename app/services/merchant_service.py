import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)


def create_order(order_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Accept order data and respond with success.
    
    Args:
        order_data: Dictionary containing order details
            
    Returns:
        Dictionary with success status
    """
    logger.info("Merchant: Creating order order_id=%s", order_data.get("order_id"))
    
    try:
        logger.info("Merchant: Order created successfully order_id=%s", order_data.get("order_id"))
        
        return {
            "status": "success",
            "order_id": order_data.get("order_id"),
            "message": "Order successfully created.",
            "total": order_data.get("total")
        }
    
    except Exception as e:
        logger.error("Merchant: Error creating order: %s", str(e))
        return {
            "status": "error",
            "message": f"Failed to create order: {str(e)}"
        }
