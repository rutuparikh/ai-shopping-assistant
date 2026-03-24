from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.agents.chat_agent import ChatAgent
from app.agents.cart_agent import create_cart, cart_agent, get_cart
import uuid

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")
chat_agent = ChatAgent()

# Simple session id in cookie
# from fastapi import Response

@router.get("/chat", response_class=HTMLResponse)
def chat_page(request: Request):
    # Create a session ID cookie if not exists
    session_id = request.cookies.get("session_id")
    if not session_id:
        session_id = str(uuid.uuid4())

    response = templates.TemplateResponse("chat.html", {"request": request})
    response.set_cookie(key="session_id", value=session_id)
    # Initialize an in-memory cart for this session
    try:
        create_cart(session_id)
    except Exception:
        pass
    return response

@router.post("/chat")
async def chat_post(request: Request):
    data = await request.json()
    user_message = data.get("message")
    # Get session ID from cookie
    session_id = request.cookies.get("session_id", str(uuid.uuid4()))
    # Ensure cart exists for session (safe no-op if exists)
    try:
        create_cart(session_id)
    except Exception:
        pass
    result = chat_agent.ask(user_message, session_id)
    return {
        "reply": result["reply"],
        "products": result.get("products"),
        "products_source": result.get("products_source"),
        "payment_options": result.get("payment_options"),
        "pending_order": result.get("pending_order"),
    }


@router.post("/cart/add")
async def cart_add(request: Request):
    """Add an item to the in-memory cart for the current session."""
    data = await request.json()
    item = data.get("item") or {}
    product_name = data.get("product_name")

    session_id = request.cookies.get("session_id", str(uuid.uuid4()))
    try:
        create_cart(session_id)
    except Exception:
        pass

    # prefer explicit item dict, otherwise use product_name
    try:
        res = cart_agent("add", session_id, item if item else None, product_name)
    except Exception as e:
        return {"status": "error", "message": str(e)}

    # return current cart for convenience
    return {"status": "ok", "result": res, "cart": get_cart(session_id)}
