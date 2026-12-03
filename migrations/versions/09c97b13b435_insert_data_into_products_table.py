"""Insert data into products table

Revision ID: 09c97b13b435
Revises: f06b467db293
Create Date: 2026-12-03 12:25:38.882434

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import column, table


# revision identifiers, used by Alembic.
revision = '09c97b13b435'
down_revision = 'f06b467db293'
branch_labels = None
depends_on = None


CATEGORIES = ["Electronics", "Books", "Clothing"]

PRODUCTS = [
    # назва, ціна, активний, категорія
    ("Laptop", 1200.0, True, "Electronics"),
    ("Smartphone LG", 800.0, True, "Electronics"),
    ("Novel", 20.0, True, "Books"),
    ("T-Shirt", 25.0, False, "Clothing"),
]


def upgrade():
    # --- Описи таблиць для bulk_insert ---
    categories_table = table("categories", column("id", sa.Integer), column("name", sa.String))
    products_table = table(
        "products",
        column("name", sa.String),
        column("price", sa.Float),
        column("active", sa.Boolean),
        column("category_id", sa.Integer),
    )

    # --- Вставка категорій ---
    op.bulk_insert(categories_table, [{"name": name} for name in CATEGORIES])

    # --- id категорій беремо з бази за назвою, а не вписуємо 1, 2, 3 вручну ---
    conn = op.get_bind()
    rows = conn.execute(
        sa.select(categories_table.c.id, categories_table.c.name)
        .where(categories_table.c.name.in_(CATEGORIES))
    ).all()
    category_ids = {name: id_ for id_, name in rows}

    # --- Вставка продуктів ---
    op.bulk_insert(products_table, [
        {"name": name, "price": price, "active": active, "category_id": category_ids[category]}
        for name, price, active, category in PRODUCTS
    ])


def downgrade():
    # Видаляємо тільки ті продукти й категорії, які вставила ця міграція
    names = ", ".join(f"'{name}'" for name, *_ in PRODUCTS)
    op.execute(f"DELETE FROM products WHERE name IN ({names})")

    categories = ", ".join(f"'{name}'" for name in CATEGORIES)
    op.execute(f"DELETE FROM categories WHERE name IN ({categories})")
