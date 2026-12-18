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

def get_categories(pet_type):
    db = get_db()

    return db.execute(
        """
        SELECT DISTINCT
            c.id,
            c.name,
            c.image_url
        FROM categories AS c
        JOIN products AS p
            ON p.category_id = c.id
        WHERE c.is_active = 1
            AND p.is_active = 1
            AND p.pet_type IN (?, 'both')
        ORDER BY c.name
        """,
        (pet_type,)
    ).fetchall()

def get_category(category_id):
    db = get_db()

    return db.execute(
        """
        SELECT id, name, description
        FROM categories
        WHERE id = ?
            AND is_active = 1
        """,
        (category_id,)
    ).fetchone()

def get_products_by_category(category_id, pet_type):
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
        WHERE p.category_id = ?
            AND p.pet_type IN (?, 'both')
            AND p.is_active = 1
            AND c.is_active = 1
        ORDER BY p.name
        """,
        (category_id, pet_type)
    ).fetchall()

def get_product_by_id(product_id):
    db = get_db()

    return db.execute(
        """
        SELECT
            p.id,
            p.name,
            p.description,
            p.price,
            p.stock,
            p.pet_type,
            c.name AS category_name
        FROM products AS p
        JOIN categories AS c
            ON p.category_id = c.id
        WHERE p.id = ?
            AND p.is_active = 1
            AND c.is_active = 1
        """,
        (product_id,)
    ).fetchone()

def get_product_images(product_id):
    db = get_db()

    return db.execute(
        """
        SELECT
            image_url,
            alt_text,
            position
        FROM product_images
        WHERE product_id = ?
        ORDER BY position
        """,
        (product_id,)
    ).fetchall()

def search_products(query):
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
        WHERE p.name LIKE ?
            AND p.is_active = 1
            AND c.is_active = 1
        ORDER BY p.name
        """,
        (f"%{query}%",)
    ).fetchall()