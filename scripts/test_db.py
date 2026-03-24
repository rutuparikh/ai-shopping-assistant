import sys
import os
from sqlalchemy import text

# Add the project root to Python path so 'app' can be imported
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.session import SessionLocal

db = SessionLocal()

try:
    # Test DB connectivity
    result = db.execute(text("SELECT 1"))
    print("DB connection test result:", result.fetchall())

    # Test products table
    query="SELECT * FROM products LIMIT 5"
    result = db.execute(text("SELECT * FROM products WHERE product_type_name ILIKE '%shirt%' LIMIT 10;"))
    rows = result.fetchall()
    print("Sample rows:", rows)
finally:
    db.close()
