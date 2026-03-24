from sqlalchemy import text
from app.db.session import SessionLocal
from app.services.llm_service import LLMService
import logging


logger = logging.getLogger(__name__)
llm = LLMService()


def sql_agent(user_query: str):

    logger.info("LLM action: product_search start query=%r", user_query)

    schema_description = """
    You have access to a PostgreSQL table named 'products'.

    Column meanings (use the right column for each part of the user request):
    - product_code: unique id
    - prod_name: product title/name (search here for product names or key terms in the title)
    - product_type_name: type/category (e.g. Shirt, Trousers, Dress) — use for "shirt", "dress", "jacket", etc.
    - product_group_name: broader group (e.g. Garments Upper body)
    - graphical_appearance_name: pattern/look (e.g. Solid, Striped, Printed)
    - colour_group_name: color (e.g. Blue, Black, White) — use for any colour mention
    - detail_desc: long text description (ALWAYS search here for descriptive terms: material, style, occasion, features like "cotton", "comfortable", "summer", "formal", "casual", "sleeveless", etc.)
    - text_to_embed: searchable text (can also search here for semantic/descriptive terms)
    - image_url: URL string
    - price: numeric price

    Rules:
    - Generate ONLY safe SELECT SQL. No INSERT, UPDATE, DELETE, DROP, ALTER.
    - Limit results to 10.
    - Break the user request into SEPARATE criteria and add ONE WHERE condition per criterion.
    - For TEXT columns use ILIKE for case-insensitive match, e.g. ILIKE '%term%'. Combine multiple conditions with AND.
    - Map each user criterion to the most specific column: colour -> colour_group_name; product type -> product_type_name; pattern -> graphical_appearance_name; any descriptive word (material, style, occasion, feature) -> search in detail_desc and/or prod_name and/or text_to_embed.
    - Do NOT use a single LIKE on one column. Always consider: if the user mentions colour, add a condition on colour_group_name; if they mention type (shirt, dress), add product_type_name; if they mention anything else (cotton, summer, formal, comfortable, etc.), add at least one condition that searches detail_desc (and optionally prod_name or text_to_embed) with ILIKE.
    - Example: "blue cotton shirt" -> WHERE colour_group_name ILIKE '%blue%' AND product_type_name ILIKE '%shirt%' AND (detail_desc ILIKE '%cotton%' OR prod_name ILIKE '%cotton%').
    """

    # Step 1: Generate SQL
    sql_prompt = f"""
    {schema_description}

    User request: "{user_query}"

    First mentally break the request into criteria (e.g. colour, product type, material, style, pattern, price). Then write a single SELECT that filters by each criterion on the appropriate column(s). Use multiple AND conditions; search detail_desc (and other text columns) for any descriptive terms. Return only the SQL query, no explanation.
    """

    sql_query = llm.chat([
        {"role": "system", "content": "You are a PostgreSQL expert. You always decompose user product requests into separate criteria and map each to the correct column, using multiple WHERE conditions with ILIKE on text columns. You always search detail_desc (and prod_name/text_to_embed when relevant) for descriptive terms, not just product type or colour."},
        {"role": "user", "content": sql_prompt}
    ])

    sql_query = sql_query.strip().replace("```sql", "").replace("```", "")

    logger.info("LLM action: product_search SQL=%s", sql_query)

    for forbidden in ["insert", "update", "delete", "drop", "alter"]:
        if forbidden in sql_query.lower():
            raise ValueError("Unsafe query detected.")


    # Step 2: Execute SQL
    db = SessionLocal()
    try:
        result = db.execute(text(sql_query))
        rows = result.fetchall()
        columns = result.keys()

        products = [dict(zip(columns, row)) for row in rows]
        logger.info("LLM action: product_search result_count=%d", len(products))

        return products
    finally:
        db.close()
