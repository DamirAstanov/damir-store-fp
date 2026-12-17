# DamirStore — CS50x Final Project

Planning document approved on December 16, 2026. It describes the agreed MVP and development plan, not implemented functionality. The architecture and implementation details may evolve during development. Target completion date: December 31, 2026.

## 1. Project Overview

- **Product:** An online store for dog and cat products, implemented as a functional MVP.
- **Goal:** An educational project, not intended for production. The goal is to learn how to build products.
- **Priority:** Understanding the implementation process and learning Python, Flask and other technologies through hands-on practice.

## 2. Tech Stack

- **Backend:** Python, Flask.
- **Database:** SQLite, sqlite3.
- **Frontend:** HTML, CSS, Bootstrap, Vanilla JavaScript, Jinja2.
- **Testing:** pytest.
- **Development Tools:** VS Code, Claude.

## 3. User Roles and Features

### Customer

Without authentication:
- Browse the product catalog and categories.
- View product details, photos, prices and descriptions.
- Register and log in.

With authentication:
- Log out.
- Add products to the shopping cart, change quantities and remove items.
- Manage saved delivery addresses.
- Top up and use the DamirBank virtual wallet.
- Proceed to checkout and enter simulated payment details if paying by test card.
- Place orders and view order history and statuses.
- Cancel eligible orders within 10 minutes.

### Administrator

- Log in to a separate admin interface; no public admin registration.
- View all orders, order details and customer information.
- Change order statuses.
- Add and edit products, prices, costs, images and stock quantities.
- Hide and restore products.
- Manage product categories.

### Order Statuses

- Processing
- Shipped
- Delivered
- Cancelled

### Payment

Payments are simulated for educational purposes. No real financial transactions are performed.

## 4. Business Logic

### Registration

Customers provide first name, last name, date of birth, username, email, password and phone number. Passwords are stored as hashes.

### Delivery Addresses

- Customers can add, edit, delete and save multiple addresses.
- A saved delivery address is selected during checkout.
- Addresses are entered manually; no maps or external address validation are required for the MVP.
- A copy of the delivery address and recipient details is preserved in the order.

### Shopping Cart

- Authentication is required to use the cart.
- The cart is persistent and belongs to the customer.
- A product quantity cannot exceed available stock when adding or updating it.
- Adding products to the cart does not reserve stock.
- Current prices, stock and product availability are checked again during checkout.

### Checkout

- The customer selects a delivery address and payment method.
- The server validates prices, stock, availability and payment.
- A successful checkout creates the order, order items and payment, reduces stock, clears the cart and updates the wallet if applicable.
- All related database changes must be atomic.
- New orders receive the Processing status.

### Order Cancellation

- Customers may cancel an order within 10 minutes while it is in Processing status.
- Cancellation changes the status to Cancelled, restores stock and refunds the simulated payment. Wallet payments are refunded to DamirBank.
- Related database changes must be atomic and must not be applied twice.
- Detailed administrator cancellation rules and status transitions can be finalized during implementation.

### Payment Methods

1. Simulated bank card payment: validate a fictional test number using the Luhn algorithm. No real card numbers or CVV are stored or needed.
2. DamirBank: an internal virtual wallet that customers can top up and use for purchases.

## 5. Architecture

The project will follow a modular monolithic architecture with separation of concerns. The storefront and administration panel will be part of the same Flask application. The application will be organized as a Python package using Flask Blueprints and the Application Factory pattern.

### Project Structure

```text
final-project/
├── app/
│   ├── __init__.py
│   ├── db.py
│   ├── helpers.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── catalog.py
│   │   ├── cart.py
│   │   ├── orders.py
│   │   ├── account.py
│   │   ├── wallet.py
│   │   └── admin.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── checkout.py
│   │   └── payments.py
│   ├── repositories/
│   │   ├── __init__.py
│   │   ├── customers.py
│   │   ├── products.py
│   │   ├── cart.py
│   │   └── orders.py
│   ├── templates/
│   │   ├── shop/
│   │   ├── admin/
│   │   └── auth/
│   └── static/
│       ├── css/
│       ├── js/
│       └── images/
├── instance/
│   └── shop.db
├── tests/
│   ├── test_auth.py
│   ├── test_cart.py
│   └── test_orders.py
├── schema.sql
├── config.py
├── requirements.txt
├── .gitignore
├── README.md
└── PROJECT.md
```

### Responsibilities

- `routes/` — HTTP requests and responses, Flask routes.
- `services/` — business logic and application operations.
- `repositories/` — SQL queries and database operations.
- `db.py` — database connection management.
- `helpers.py` — reusable utility functions.
- `templates/` — HTML and Jinja2 templates.
- `static/` — CSS, JavaScript and images.
- `tests/` — automated tests.
- `config.py` — application configuration.

### Architecture Flexibility

The proposed structure is preliminary and may change during development. New modules will be introduced when necessary. JSON APIs and asynchronous JavaScript will be explored gradually during development. Understanding architectural decisions through practical implementation is more important than following a predefined structure strictly.

## 6. Database

The approved SQLite schema consists of 11 tables. The full SQL definitions are in `schema.sql`.

| Table | Responsibility |
| --- | --- |
| `customers` | Customer accounts and current DamirBank balances |
| `admins` | Administrative accounts |
| `addresses` | Saved delivery addresses |
| `categories` | Product categories |
| `products` | Catalog, prices, costs and stock quantities |
| `product_images` | Multiple ordered images per product |
| `cart_items` | Persistent shopping cart items |
| `orders` | Orders, delivery snapshots and order statuses |
| `order_items` | Purchased products and purchase-time snapshots |
| `payments` | Simulated order payments and refunds |
| `wallet_transactions` | DamirBank deposits, purchases and refunds |

### Entity-Relationship Diagram

```mermaid
erDiagram
    customers ||--o{ addresses : has
    customers ||--o{ cart_items : has
    customers ||--o{ orders : places
    customers ||--o{ wallet_transactions : owns
    categories ||--o{ products : contains
    products ||--o{ product_images : has
    products ||--o{ cart_items : added
    products ||--o{ order_items : purchased
    orders ||--o{ order_items : contains
    orders ||--o| payments : has
    orders o|--o{ wallet_transactions : relates
    customers {
        INTEGER id PK
        TEXT name
        TEXT surname
        TEXT birth_date
        TEXT login UK
        TEXT email UK
        TEXT phone UK
        TEXT password_hash
        INTEGER balance
        TEXT created_at
    }
    admins {
        INTEGER id PK
        TEXT name
        TEXT surname
        TEXT login UK
        TEXT email UK
        TEXT password_hash
        INTEGER is_active
        TEXT created_at
    }
    addresses {
        INTEGER id PK
        INTEGER customer_id FK
        TEXT label
        TEXT country
        TEXT city
        TEXT street
        TEXT building
        TEXT apartment
        TEXT postal_code
        TEXT created_at
    }
    categories {
        INTEGER id PK
        TEXT name UK
        TEXT description
        TEXT image_url
        INTEGER is_active
    }
    products {
        INTEGER id PK
        INTEGER category_id FK
        TEXT sku UK
        TEXT name
        TEXT description
        INTEGER price
        INTEGER cost_price
        INTEGER stock
        INTEGER is_active
        TEXT created_at
    }
    product_images {
        INTEGER id PK
        INTEGER product_id FK
        TEXT image_url
        TEXT alt_text
        INTEGER position
    }
    cart_items {
        INTEGER id PK
        INTEGER customer_id FK
        INTEGER product_id FK
        INTEGER quantity
        TEXT created_at
    }
    orders {
        INTEGER id PK
        INTEGER customer_id FK
        INTEGER total_amount
        TEXT status
        TEXT shipping_address
        TEXT recipient_name
        TEXT recipient_phone
        TEXT created_at
        TEXT updated_at
        TEXT cancelled_at
    }
    order_items {
        INTEGER id PK
        INTEGER order_id FK
        INTEGER product_id FK
        TEXT product_name
        TEXT product_sku
        INTEGER quantity
        INTEGER unit_price
        INTEGER unit_cost
    }
    payments {
        INTEGER id PK
        INTEGER order_id FK,UK
        TEXT method
        INTEGER amount
        TEXT status
        TEXT created_at
        TEXT refunded_at
    }
    wallet_transactions {
        INTEGER id PK
        INTEGER customer_id FK
        INTEGER order_id FK
        INTEGER amount
        TEXT type
        TEXT created_at
    }
```

The diagram shows database-enforced cardinalities. A successful order must contain at least one item and exactly one payment; those requirements are enforced by checkout logic, not by foreign keys alone.

### Data Integrity

- Enable foreign key enforcement on each SQLite connection.
- Use primary keys, foreign keys, `NOT NULL`, `UNIQUE`, `CHECK` and `STRICT` tables.
- Store monetary values as integer cents and prevent negative stock or balances.
- Use parameterized SQL queries.
- Use soft deletion for products and categories. Keep historical order items and delivery snapshots.
- Use SQL transactions for checkout, cancellation and wallet changes.
- Validate order ownership, payment amounts, order status transitions, stock and wallet consistency in the application.
- Prevent duplicate purchases and refunds for the same order. Repeated deposits are allowed.
- Product images are stored as files; the database stores their paths and display order.

`schema.sql` is intended for creating a new database, not migrating an existing one. Additional indexes and stronger cross-table constraints can be considered during implementation.


## 7. UI/UX

### Branding

- Store name: DamirStore.
- Virtual wallet: DamirBank.
- Interface language: English.

### Storefront

- Design reference: https://www.fredfelia.com/
- Clean, modern e-commerce design.
- Product catalog and category navigation.
- Product pages with image galleries.
- Shopping cart and checkout.
- Customer account, saved addresses, order history, and virtual wallet.
- Responsive design for desktop and mobile devices.

### Administration Panel

- Separate administrative interface.
- Sidebar navigation.
- Product and category management.
- Inventory management.
- Order management.
- Customer information.
- Basic business analytics.

### Dashboard Analytics

- Total revenue.
- Gross profit.
- Total number of orders.
- Orders by status.
- Total number of customers.
- Total number of active products.
- Recent orders.

Exclude cancelled orders from revenue and gross profit calculations. The exact reporting rules can be finalized during implementation.

### Development Priority

Backend engineering is the primary educational focus of the project. Frontend design, styling, and responsive layouts may be implemented with AI assistance. The visual design may change during development.

## 8. Testing

The project will use pytest for automated testing.

### Testing Types

- Unit testing — individual Python functions.
- Integration testing — interaction between Flask, business logic, and SQLite.
- Manual testing — storefront and administration panel functionality.

### Testing Scope

- Customer registration and authentication.
- Administrator authentication and permissions.
- Product and category management.
- Shopping cart operations.
- Delivery address management.
- Luhn algorithm validation.
- DamirBank deposits, purchases, and refunds.
- Order placement and cancellation.
- Database transactions and data integrity.

### Testing Environment

Automated tests will use a separate test database to prevent modification of application data. Tests will be developed alongside application functionality. Learning pytest and automated testing is part of the educational goals of the project.

## 9. Development Roadmap

1. Set up the project and application architecture.
2. Create the database and configure SQLite connections.
3. Implement registration, authentication, and sessions.
4. Implement the product catalog and product pages.
5. Implement administrative product and category management.
6. Implement the shopping cart.
7. Implement saved delivery addresses.
8. Implement DamirBank and simulated card payments.
9. Implement order placement and cancellation.
10. Implement administrative order management and analytics.
11. Explore JSON APIs, Fetch API, and dynamic interface functionality.
12. Complete testing, documentation, and CS50x final project submission.

**Target completion date: December 31, 2026.**

The roadmap is a working sequence and may change during development. Tests are written throughout the project, not only at the final stage. Understanding the code and learning through practical implementation remain the primary goals.
