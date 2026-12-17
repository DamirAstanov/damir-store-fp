"""Product catalog, category and product page routes."""
from flask import Blueprint, abort, render_template
from app.repositories.catalog import (
    get_random_products,
    get_categories,
    get_category,
    get_products_by_category
)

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

@bp.get("/catalog/<pet_type>/<int:category_id>")
def category(pet_type, category_id):

    if pet_type not in ("dog", "cat"):
        abort(404)

    category = get_category(category_id)

    if category is None:
        abort(404)

    products = get_products_by_category(
        category_id, pet_type
    )

    return render_template(
        "shop/category.html",
        category=category,
        products=products,
        pet_type=pet_type
    )