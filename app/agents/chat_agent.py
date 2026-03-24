import json
import logging
from app.services.llm_service import LLMService
from app.agents.sql_agent import sql_agent
from app.agents.cart_agent import cart_agent, create_cart
from app.agents.token_agent import token_agent
from app.agents.checkout_agent import create_order as checkout_create_order, confirm_order as checkout_confirm_order


logger = logging.getLogger(__name__)


class ChatAgent:
    def __init__(self):
        self.llm = LLMService()
        self.sessions = {}
        self.last_search = {}  # session_id -> last sql_agent query (for follow-up filter context)

        # Tool definitions (OpenAI function style)
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "sql_agent",
                    "description": "Query the products database. Use for every product search AND when the user asks to filter or refine previous results (e.g. 'only formal ones from these'). For follow-ups, call with a query that combines the previous search with the new filter so the UI can show the filtered product cards.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Product search query (e.g. 'black leggings', or 'formal black leggings' when refining previous 'black leggings' results)"
                            }
                        },
                        "required": ["query"]
                    }
                }
            }
            ,
            {
                "type": "function",
                "function": {
                    "name": "token_agent",
                    "description": "Fetch stored payment tokens for the current user so they can choose a card/token at checkout.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "user_id": {
                                "type": "string",
                                "description": "Simple user identifier; for demo purposes this can default to 'user_123'."
                            }
                        }
                    }
                }
            }
            ,
            {
                "type": "function",
                "function": {
                    "name": "cart_agent",
                    "description": "Manage session cart: create/add/get/clear. Do NOT use for checkout; use checkout_agent for that.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "action": {
                                "type": "string",
                                "description": "One of: create, add, get, clear"
                            },
                            "product_name": {
                                "type": "string",
                                "description": "Product name or description when action=add."
                            },
                            "item": {
                                "type": "object",
                                "description": "Optional: Item object with keys like 'name', 'price', 'quantity' when action=add"
                            }
                        },
                        "required": ["action"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "checkout_agent",
                    "description": "Create or confirm an order. Use create_order after the user has selected a payment token; use confirm_order after the user confirms the order.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "action": {
                                "type": "string",
                                "description": "One of: create_order, confirm_order"
                            },
                            "token_id": {
                                "type": "string",
                                "description": "Payment token id (e.g. tok_visa_1). Required for create_order."
                            },
                            "order_id": {
                                "type": "string",
                                "description": "Order id from the create_order result. Required for confirm_order."
                            }
                        },
                        "required": ["action"]
                    }
                }
            }
        ]

    def ask(self, user_message: str, session_id: str):

        if session_id not in self.sessions:
            system_msg = """You are an AI shopping assistant helping users find products and manage their shopping cart.

When a user wants to:
- Search/browse products: Use sql_agent tool with a query.
- Filter or refine previous results (e.g. "show only formal ones from these", "from the results above, only red"): You MUST call sql_agent again with a new query that combines the previous search with the new filter (e.g. previous was "black leggings", user says "only formal" -> call sql_agent with "formal black leggings"). Do not answer from the previous tool result alone; always run a new search so the UI can display the filtered product cards.
- Add items to cart: Use cart_agent with action='add' and product_name (e.g., action='add', product_name='Nike running shoes')
- View cart: Use cart_agent with action='get'
- Clear cart: Use cart_agent with action='clear'
- Checkout: When the user asks to checkout, ONLY call token_agent (user_id='user_123' for demo) to show payment token options. Do not create the order yet. When the user selects a token (e.g. says \"use token tok_visa_1\" or clicks Select in the UI), call checkout_agent with action='create_order' and that token_id. Then ask the user to confirm the order. When the user confirms (yes/confirm), call checkout_agent with action='confirm_order' and the order_id from the previous create_order result.

Always be helpful and concise."""
            self.sessions[session_id] = [
                {"role": "system", "content": system_msg}
            ]
            # Ensure an in-memory cart exists for this session
            try:
                create_cart(session_id)
            except Exception:
                pass

        # Inject previous search context so LLM can form a combined query for filter/refine requests
        if session_id in self.last_search:
            context = f"[Previous product search was: \"{self.last_search[session_id]}\". If the user is filtering or refining these results, call sql_agent with a query that combines that with the new filter.]\n\n"
            user_content = context + user_message
        else:
            user_content = user_message
        logger.info("LLM: user_message session_id=%s content=%r", session_id, user_content)
        self.sessions[session_id].append(
            {"role": "user", "content": user_content}
        )

        # Step 1: Let LLM decide tool usage
        response = self.llm.chat_with_tools(
            messages=self.sessions[session_id],
            tools=self.tools
        )

        # Step 2: Check if tool call exists
        if response.tool_calls:

            tool_call = response.tool_calls[0]
            tool_name = tool_call.function.name
            arguments = json.loads(tool_call.function.arguments)
            logger.info("LLM: tool_call name=%s args=%s session_id=%s", tool_name, arguments, session_id)

            # Call tool
            if tool_name == "sql_agent":
                query = arguments["query"]
                self.last_search[session_id] = query
                tool_result = sql_agent(query)
            elif tool_name == "token_agent":
                user_id = arguments.get("user_id") or "user_123"
                tool_result = token_agent(user_id)
            elif tool_name == "cart_agent":
                action = arguments.get("action")
                item = arguments.get("item")
                product_name = arguments.get("product_name")
                tool_result = cart_agent(action, session_id, item, product_name)
            elif tool_name == "checkout_agent":
                action = arguments.get("action")
                if action == "create_order":
                    token_id = arguments.get("token_id")
                    if not token_id:
                        tool_result = {"error": "token_id is required for create_order.", "status": "error"}
                    else:
                        tool_result = checkout_create_order(session_id, token_id)
                elif action == "confirm_order":
                    order_id = arguments.get("order_id")
                    if not order_id:
                        tool_result = {"error": "order_id is required for confirm_order.", "status": "error"}
                    else:
                        tool_result = checkout_confirm_order(session_id, order_id)
                else:
                    tool_result = {"error": f"Unknown action: {action}", "status": "error"}

            # Add tool result to conversation
            tool_text = f"Tool {tool_name} returned:\n{json.dumps(tool_result, indent=2, default=str)}"
            self.sessions[session_id].append({
                "role": "assistant",
                "content": tool_text
            })

            # Step 3: Final LLM call with tool result
            final_response = self.llm.chat(
                self.sessions[session_id]
            )

            self.sessions[session_id].append(
                {"role": "assistant", "content": final_response}
            )

            # Return reply, products, payment_options, pending_order for frontend
            products = None
            products_source = None
            payment_options = None  # list of tokens when user is choosing payment at checkout
            pending_order = None  # { order_id, ... } when waiting for user to confirm
            if tool_name == "token_agent" and isinstance(tool_result, list) and len(tool_result) > 0:
                payment_options = tool_result
            elif tool_name == "checkout_agent" and isinstance(tool_result, dict) and tool_result.get("status") == "pending":
                pending_order = {"order_id": tool_result.get("order_id"), "total": tool_result.get("total"), "token_display": tool_result.get("token_display")}
            elif isinstance(tool_result, list) and len(tool_result) > 0:
                products = tool_result
                products_source = "cart" if tool_name == "cart_agent" else "search"
            elif isinstance(tool_result, dict):
                items = tool_result.get("items")
                if not isinstance(items, list) and "summary" in tool_result:
                    items = (tool_result.get("summary") or {}).get("items")
                if isinstance(items, list) and len(items) > 0:
                    products = items
                    products_source = "cart"
            result_payload = {
                "reply": final_response,
                "products": products,
                "products_source": products_source,
                "payment_options": payment_options,
                "pending_order": pending_order,
            }
            logger.info(
                "LLM: response_payload session_id=%s summary=%s",
                session_id,
                {
                    "has_products": bool(products),
                    "products_source": products_source,
                    "token_options": len(payment_options or []),
                    "has_pending_order": bool(pending_order),
                },
            )
            return result_payload

        # If no tool needed
        self.sessions[session_id].append(
            {"role": "assistant", "content": response.content}
        )

        return {"reply": response.content, "products": None}
