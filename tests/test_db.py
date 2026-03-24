from sqlalchemy import text
from app.db.session import SessionLocal

db = SessionLocal()

try:
    # Simple query to check connectivity
    result = db.execute(text("SELECT 1"))
    print("DB Connection successful, result:", result.fetchall())
finally:
    db.close()
