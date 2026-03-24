from fastapi import APIRouter, Request
from app.services.merchant_service import create_order as merchant_create_order

router = APIRouter(prefix="/merchant", tags=["merchant"])


@router.post("/createOrder")
async def create_order(request: Request):
    """
    Create a new order with the provided order items.
    
    Accepts JSON payload with order details and stores it in orders.json file.
    
    Example request body:
    {
        "order_id": "ord_12345",
        "session_id": "session_id",
        "items": [
            {
                "id": "product_1",
                "name": "Product Name",
                "price": 19.99,
                "quantity": 2
            }
        ],
        "total": 39.98,
        "token_id": "tok_visa_1",
        "token_display": "Visa ****1234"
    }
    
    Returns:
    {
        "status": "success",
        "order_id": "ord_12345",
        "message": "Order successfully created and stored.",
        "total": 39.98
    }
    """
    try:
        order_data = await request.json()
        
        # Validate required fields
        required_fields = ["order_id", "items", "total"]
        for field in required_fields:
            if field not in order_data:
                return {
                    "status": "error",
                    "message": f"Missing required field: {field}"
                }, 400
        
        # Call merchant service to store order
        result = merchant_create_order(order_data)
        
        # Return success response
        if result.get("status") == "success":
            return {
                "status": "success",
                "order_id": result.get("order_id"),
                "message": result.get("message"),
                "total": result.get("total")
            }, 200
        else:
            return {
                "status": "error",
                "message": result.get("message")
            }, 500
    
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error processing order: {str(e)}"
        }, 500
