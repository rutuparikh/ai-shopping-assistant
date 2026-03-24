import logging
from fastapi import FastAPI
from app.api.v1.shopping import router as shopping_router
from app.api.v1.merchant import router as merchant_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)

app = FastAPI(title="AI Shopping Assistant")

app.include_router(shopping_router)
app.include_router(merchant_router)
