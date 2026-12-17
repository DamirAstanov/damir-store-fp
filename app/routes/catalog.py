"""Product catalog, category and product page routes."""
from flask import Blueprint, render_template

bp = Blueprint("catalog", __name__)

@bp.get("/")
def index():
    """Show the store home page."""
    return render_template("shop/index.html")