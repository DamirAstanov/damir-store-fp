PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

-- 1. Categories

INSERT INTO categories (name, description, image_url)
VALUES
    ('Toys', 'Toys for active and playful pets.',
        'images/categories/toys.jpg'),

    ('Beds', 'Comfortable beds for everyday rest.',
        'images/categories/beds.jpg'),

    ('Bowls', 'Feeding and drinking bowls.',
        'images/categories/bowls.jpg');


-- 2. Products

INSERT INTO products (
    category_id,
    sku,
    name,
    description,
    price,
    cost_price,
    stock,
    pet_type
)
VALUES
    -- Dogs: Toys

    (
        (SELECT id FROM categories WHERE name = 'Toys'),
        'DOG-001', 'Rubber Ball',
        'Durable rubber ball for active dogs.',
        899, 300, 25, 'dog'
    ),
    (
        (SELECT id FROM categories WHERE name = 'Toys'),
        'DOG-002', 'Cotton Rope Toy',
        'Cotton rope toy for interactive play.',
        1299, 450, 20, 'dog'
    ),

    -- Dogs: Beds

    (
        (SELECT id FROM categories WHERE name = 'Beds'),
        'DOG-003', 'Soft Dog Bed',
        'Soft and comfortable bed for everyday rest.',
        3999, 1800, 10, 'dog'
    ),
    (
        (SELECT id FROM categories WHERE name = 'Beds'),
        'DOG-004', 'Orthopedic Dog Bed',
        'Supportive bed with orthopedic foam.',
        6999, 3200, 8, 'dog'
    ),

    -- Dogs: Bowls

    (
        (SELECT id FROM categories WHERE name = 'Bowls'),
        'DOG-005', 'Stainless Steel Bowl',
        'Durable stainless steel feeding bowl.',
        1299, 400, 30, 'dog'
    ),
    (
        (SELECT id FROM categories WHERE name = 'Bowls'),
        'DOG-006', 'Slow Feeder',
        'Feeding bowl designed to encourage slower eating.',
        1999, 700, 20, 'dog'
    ),

    -- Cats: Toys

    (
        (SELECT id FROM categories WHERE name = 'Toys'),
        'CAT-001', 'Feather Wand',
        'Interactive feather toy for playful cats.',
        799, 250, 30, 'cat'
    ),
    (
        (SELECT id FROM categories WHERE name = 'Toys'),
        'CAT-002', 'Mouse Toy',
        'Lightweight mouse toy for daily play.',
        599, 150, 40, 'cat'
    ),

    -- Cats: Beds

    (
        (SELECT id FROM categories WHERE name = 'Beds'),
        'CAT-003', 'Round Cat Bed',
        'Cozy round bed with soft padding.',
        2999, 1200, 15, 'cat'
    ),
    (
        (SELECT id FROM categories WHERE name = 'Beds'),
        'CAT-004', 'Cat Cave',
        'Enclosed bed offering a private resting space.',
        4499, 2000, 10, 'cat'
    ),

    -- Cats: Bowls

    (
        (SELECT id FROM categories WHERE name = 'Bowls'),
        'CAT-005', 'Ceramic Cat Bowl',
        'Easy-to-clean ceramic feeding bowl.',
        999, 350, 25, 'cat'
    ),
    (
        (SELECT id FROM categories WHERE name = 'Bowls'),
        'CAT-006', 'Elevated Cat Bowl',
        'Raised ceramic bowl for comfortable feeding.',
        1699, 700, 15, 'cat'
    );


-- 3. Product images

INSERT INTO product_images (
    product_id,
    image_url,
    alt_text,
    position
)
SELECT
    id,
    'images/products/' || LOWER(sku) || '.jpg',
    name,
    0
FROM products
WHERE sku IN (
    'DOG-001', 'DOG-002', 'DOG-003',
    'DOG-004', 'DOG-005', 'DOG-006',
    'CAT-001', 'CAT-002', 'CAT-003',
    'CAT-004', 'CAT-005', 'CAT-006'
);

COMMIT;