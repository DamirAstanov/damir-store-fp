"""Product catalog, category and product page routes."""
from flask import Blueprint, render_template
from app.repositories.catalog import get_random_products, get_categories

bp = Blueprint("catalog", __name__)

@bp.get("/")
def index():
    products = get_random_products()

    return render_template(
        "shop/index.html",
        products=products
    )

@bp.get("/about")
def about():
    return render_template(
        "shop/about.html"
     )

@bp.get("/catalog")
def catalog():
    dog_categories = get_categories("dog")
    cat_categories = get_categories("cat")

    return render_template(
        "shop/catalog.html",
        dog_categories=dog_categories,
        cat_categories=cat_categories
    )