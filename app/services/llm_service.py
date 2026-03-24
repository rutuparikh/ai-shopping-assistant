# OpenAI API wrapper
import os
from dotenv import load_dotenv
# import openai

# Load .env file
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY is not set in .env file")

# openai.api_key = OPENAI_API_KEY


# class LLMService:
#     """
#     Wrapper for OpenAI LLM API
#     """

#     def __init__(self, model: str = "gpt-3.5-turbo", temperature: float = 0.7):
#         self.model = model
#         self.temperature = temperature

#     def chat(self, messages: list):
#         """
#         messages: list of dicts, e.g.,
#         [{"role": "system", "content": "You are a helpful shopping assistant."},
#          {"role": "user", "content": "Show me red T-shirts"}]
#         """
#         try:
#             response = openai.ChatCompletion.create(
#                 model=self.model,
#                 messages=messages,
#                 temperature=self.temperature
#             )
#             return response.choices[0].message.content
#         except Exception as e:
#             print(f"Error calling OpenAI API: {e}")
#             return None

#     def embed_text(self, text: str, model: str = "text-embedding-3-small"):
#         """
#         Generate embeddings for a given text
#         """
#         try:
#             response = openai.Embedding.create(
#                 input=text,
#                 model=model
#             )
#             return response.data[0].embedding
#         except Exception as e:
#             print(f"Error generating embedding: {e}")
#             return None

from openai import OpenAI

class LLMService:
    def __init__(self):
        self.client = OpenAI(api_key=OPENAI_API_KEY)

    def chat(self, messages):
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages
        )
        return response.choices[0].message.content

    def chat_with_tools(self, messages, tools):
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            tools=tools,
            tool_choice="auto"
        )
        return response.choices[0].message
