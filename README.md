# DamirStore

#### Video Demo: <URL HERE>

#### Description:

DamirStore is an online store for dog and cat products, built with Python, Flask and SQLite as my CS50x Final Project. Customers can browse a catalog, create an account, keep a persistent shopping cart, save delivery addresses, top up a virtual wallet called DamirBank and place orders that are paid from that wallet. Every payment is simulated: the store never handles real money or real card data.

The goal of the project was to build a complete e-commerce flow, from browsing to a paid order, while keeping the data correct in every situation. The most important rules are enforced on the server and in the database: a customer can never buy more units than are in stock, spend more than their balance, or see another customer's addresses, cart or orders.

## Features

### Storefront

- **Home page** with a hero section and a random selection of products.
- **Catalog** organised by pet: a Dogs tab and a Cats tab, each with its own categories (toys, beds, bowls). The selected tab is remembered in the URL, so the Back button returns to the same pet.
- **Category pages** that list the active products of one category for one type of pet.
- **Product pages** with an image gallery, the price, stock status and a description.
- **Search** by product name from the header on every page.
- **About Us** page.
- Hidden products and hidden categories never appear in the storefront.

### Customer accounts

- **Registration** with first name, last name, date of birth, login, email, phone and password. Every field is validated on the server. Logins and emails are stored in lowercase and phone numbers without spaces or brackets, so `Damir@Example.com` and `damir@example.com` cannot become two accounts.
- **Login** with either the login or the email address, and **logout**.
- **My account** page with the profile, the member-since date and the DamirBank balance.
- **Delivery addresses**: customers can add, edit and delete as many addresses as they need.

### Shopping cart

- The cart opens as a side panel on every page and updates without reloading the page.
- Products are added from the product page; quantities are changed with plus and minus buttons, and items can be removed.
- The header shows the number of units in the cart.
- The cart belongs to the account and is stored in the database, so it is still there after logging out and back in.
- Prices are always read from the products table, never from the browser. The cart cannot hold more units than are in stock, and a product that was hidden stays visible in the cart with a warning but is not counted in the total.

### DamirBank wallet

- A wallet page with the current balance and the transaction history.
- Top-ups with quick buttons ($10, $25, $50, $100) or any amount from $1.00 to $1,000.00.
- Purchases appear in the history together with their order number.

### Checkout and orders

- A checkout page where the customer chooses a saved delivery address and pays with DamirBank.
- The order summary warns about items that are no longer available or out of stock, and about a balance that is too low.
- Placing an order creates the order, saves its items, reduces the stock, records the payment, charges the wallet and empties the cart.
- **My orders** lists all orders with their date, number of items, total and status (Processing, Shipped, Delivered or Cancelled).
- Each order has a detail page with its items, delivery address, recipient and payment.

## Technologies

- **Backend:** Python 3 and Flask, organised with Blueprints and the application factory pattern.
- **Database:** SQLite through Python's standard `sqlite3` module, with hand-written SQL and no ORM.
- **Frontend:** Jinja2 templates, Bootstrap 5, Bootstrap Icons, custom CSS and vanilla JavaScript with the Fetch API.
- **Security:** password hashing with Werkzeug and signed Flask session cookies.
- **Testing:** pytest.
- **Configuration:** python-dotenv.

## Project structure

```text
app/
├── __init__.py        create_app(): configuration, Blueprints, CSRF check, template filters
├── db.py              one SQLite connection per request, with foreign keys enabled
├── helpers.py         CSRF tokens, login_required, safe redirects, date and money formatting
├── routes/            HTTP layer: one Blueprint per area
├── services/          business rules and transactions
├── repositories/      SQL queries
├── templates/         Jinja2 pages and shared components
└── static/            CSS, JavaScript and images
tests/                 pytest test suite
schema.sql             database schema
seed.sql               sample categories, products and images
config.py              application settings
```

The application is split into three layers, so every file has one job:

- **Routes** (`app/routes/`) read the request, call a service and return a page, a redirect or JSON. They contain no SQL and no business rules.
  - `catalog.py`: home, catalog, category, product, search and About Us pages.
  - `auth.py`: registration, login and logout. It also loads the logged-in customer before every request.
  - `account.py`: the account page and delivery addresses.
  - `cart.py`: a small JSON API used by the cart panel: `GET /cart`, `POST /cart/add`, `/cart/update` and `/cart/remove`.
  - `wallet.py`: the DamirBank page and top-ups.
  - `orders.py`: checkout, the order list and the order detail page.
- **Services** (`app/services/`) hold the rules: `auth.py` validates registrations and checks passwords, `account.py` validates addresses, `cart.py` enforces quantities and stock, `wallet.py` converts dollars to cents and applies top-up limits, and `checkout.py` turns a cart into a paid order.
- **Repositories** (`app/repositories/`) contain only SQL, one file per area: `catalog.py`, `customers.py`, `addresses.py`, `cart.py`, `wallet.py` and `orders.py`.

Static JavaScript is kept small: `scripts.js` handles the search panel, the catalog tabs and confirmation dialogs, and `cart.js` talks to the cart API and redraws the cart panel.

## Database

The schema in `schema.sql` has eleven tables: `customers`, `admins`, `addresses`, `categories`, `products`, `product_images`, `cart_items`, `orders`, `order_items`, `payments` and `wallet_transactions`. All tables are `STRICT`, so SQLite refuses a value of the wrong type, and foreign keys are switched on for every connection.

## Design decisions

**Money is stored as integer cents.** `$12.99` is stored as `1299`. Floating-point numbers cannot represent most decimal amounts exactly: in Python, `float("0.29") * 100` is `28.999999999999996`. For the same reason, amounts typed by customers are parsed as text, dollars and cents separately, and never through `float`.

**Checkout is one transaction.** Placing an order writes to six tables. All steps run inside a single `BEGIN IMMEDIATE` transaction: if any step fails, everything is rolled back and the database looks exactly as before. `IMMEDIATE` takes the write lock before the stock and balance are checked, so two customers cannot both buy the last unit of a product. The stock is protected three times: by a check with a clear error message, by `UPDATE ... WHERE stock >= ?`, and by `CHECK (stock >= 0)` in the schema.

**Orders keep snapshots.** An order stores a copy of the delivery address, the recipient's name and phone, and each product's name, SKU, price and cost at the moment of purchase. Later changes to a product or an address do not change past orders.

**The wallet balance is stored twice on purpose.** `customers.balance` gives the current balance quickly, and `wallet_transactions` gives the full history. Both are always changed in the same transaction, so the balance always equals the sum of the history. Updates use `balance = balance + ?`, which SQLite calculates itself, so two requests cannot overwrite each other's change.

**The server never trusts the browser.** Prices, totals, stock and the customer's identity are always read from the database and the session. A customer id sent in a form is ignored, and every query for addresses, cart items and orders also filters by the logged-in customer. Another customer's address or order returns "404 Not Found", which does not even confirm that it exists.

**Security.** Passwords are stored only as Werkzeug hashes. Every form that changes data carries a CSRF token, and the session cookie uses `SameSite=Lax`. A failed login shows the same message for an unknown account and a wrong password. The redirect after login only accepts paths on this site. Logging out requires a POST request, so a link or an image on another site cannot log a customer out.

## Installation

Requirements: Python 3.11 or newer (the project was developed with Python 3.14) and the `sqlite3` command-line tool. These commands are for macOS or Linux and are run from the project folder.

1. Create a virtual environment and install the dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Create the `.env` file and set a random secret key. The application does not start without one.

   ```bash
   cp .env.example .env
   python -c "import secrets; print(secrets.token_hex(32))"
   ```

   Paste the printed value after `SECRET_KEY=` in `.env`.

3. Create the database and load the sample products:

   ```bash
   sqlite3 instance/shop.db < schema.sql
   sqlite3 instance/shop.db < seed.sql
   ```

   `schema.sql` creates a new database. Do not run it on an existing database.

## Running

```bash
flask --app app run --debug
```

Open http://127.0.0.1:5000 in a browser. To try a purchase, create an account, add a delivery address, top up DamirBank, add products to the cart and press Checkout.

If port 5000 is busy (on macOS the AirPlay Receiver often uses it), choose another port:

```bash
flask --app app run --debug --port 5001
```

## Testing

```bash
python -m pytest
```

The suite has 160 tests. Each test creates a new temporary SQLite database from `schema.sql`, so the tests never touch `instance/shop.db`. The tests cover registration and login, CSRF protection, addresses, the cart, top-ups and checkout. Every refused checkout is checked to leave all tables unchanged, and some tests make a write fail halfway to prove that the whole transaction is rolled back.

## Limitations and future work

- The administration panel is planned but not built yet. Order statuses, products and categories are currently changed directly in the database.
- Orders can be paid only with DamirBank. Simulated card payments with a Luhn check are planned.
- Customers cannot cancel an order yet.
- Customers cannot yet edit their profile, change their password or reset a forgotten password.

## Credits

Payment method logos in the footer are by [Datatrans](https://github.com/datatrans/payment-logos), licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
