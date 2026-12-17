# DamirStore

An educational online store for dog and cat products, built as a CS50x Final Project with Python, Flask and SQLite.

**Status:** initial setup. Configuration and the application factory are implemented. Database access, Blueprints, routes and tests are not implemented yet. See `PROJECT.md` for the full plan and roadmap.

## Tech Stack

- **Backend:** Python, Flask
- **Database:** SQLite through the standard `sqlite3` module, without an ORM
- **Frontend:** HTML, CSS, Bootstrap, Jinja2, Vanilla JavaScript
- **Testing:** pytest
- **Configuration:** python-dotenv

## Architecture

DamirStore is a modular monolith: the storefront and the administration panel are parts of one Flask application, divided into layers with separate responsibilities.

```text
Browser -> routes -> services -> repositories -> SQLite
```

- **Routes** read the HTTP request and return a response.
- **Services** apply business rules, such as checkout and order cancellation.
- **Repositories** run SQL queries.

Simple operations without business rules may call a repository directly from a route.

## Project Structure

| Path | Purpose |
| --- | --- |
| `app/__init__.py` | Application factory (`create_app`): loads configuration and checks `SECRET_KEY`; will also register Blueprints and initialize components |
| `app/db.py` | SQLite connection management and database initialization |
| `app/helpers.py` | Reusable utility functions |
| `app/routes/auth.py` | Registration, login and logout |
| `app/routes/catalog.py` | Product catalog, categories and product pages |
| `app/routes/cart.py` | Shopping cart |
| `app/routes/orders.py` | Checkout, order history and cancellation |
| `app/routes/account.py` | Customer account and delivery addresses |
| `app/routes/wallet.py` | DamirBank virtual wallet |
| `app/routes/admin.py` | Administration panel |
| `app/services/` | Business logic |
| `app/repositories/` | SQL queries and database operations |
| `app/templates/` | Jinja2 templates: `shop/`, `auth/`, `admin/` |
| `app/static/` | Static files: `css/`, `js/`, `images/` |
| `instance/` | Local database; its contents are not committed |
| `tests/` | Automated tests, which will use a separate test database |
| `config.py` | `Config` class with default settings; loads `.env` |
| `schema.sql` | Database schema for creating a new database |
| `requirements.txt` | Python dependencies |
| `.env` | Local secrets; never committed |
| `.env.example` | Template for `.env` without real secrets |
| `PROJECT.md` | Project plan, business rules and roadmap |
| `AGENTS.md` | Instructions for AI assistants |

Empty directories contain a `.gitkeep` file so that Git can track them.

## Installation

Run these commands from the project root (macOS or Linux). The project uses a Conda environment named `final-project`. Create it once, if it does not exist yet:

```bash
conda create -n final-project python=3.14
```

Activate the environment and install the dependencies:

```bash
conda activate final-project
python -m pip install -r requirements.txt
```

If `.env` does not exist yet, create it from the template:

```bash
cp .env.example .env
```

Generate a random key and set it as the `SECRET_KEY` value in `.env`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## Configuration

`config.py` loads `.env` automatically. Variables already set in the terminal take precedence over `.env`.

| Setting | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | from the environment or `.env` | Signs session cookies; the application does not start without it |
| `DATABASE` | `instance/shop.db` in the project root | Path to the SQLite database |
| `TESTING` | `False` | Flask testing mode |
| `DEBUG` | `False` | Flask debug mode; enabled with the `--debug` option |

`create_app()` accepts an optional dictionary that overrides these defaults, for example to use a separate test database.

## Running

```bash
flask --app app run --debug
```

The application is served at http://127.0.0.1:5000. Until the first route is added, every page returns 404.

## Testing

> Available after the first tests are added.

```bash
python -m pytest
```
