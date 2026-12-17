from app.db import get_db


def get_random_products(limit=4):
    db = get_db()

    return db.execute(
        """
        SELECT
            p.id,
            p.name,
            p.price,
            c.name AS category_name,
            (
                SELECT image_url
                FROM product_images
                WHERE product_id = p.id
                ORDER BY position
                LIMIT 1
            ) AS image_url
        FROM products AS p
        JOIN categories AS c
            ON p.category_id = c.id
        WHERE p.is_active = 1
            AND c.is_active = 1
        ORDER BY RANDOM()
        LIMIT ?
        """,
        (limit,)
    ).fetchall()