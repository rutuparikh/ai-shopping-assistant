import sys
from pathlib import Path

# Add the parent directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.agents.chat_agent import ChatAgent

if __name__ == "__main__":
    agent = ChatAgent()
    result = agent.ask("Show me red T-shirts under $50", session_id="test-session")
    print(result["reply"])
    if result.get("products"):
        print("\nProducts:", result["products"])
