"""Product catalog, category and product page routes."""
from flask import Blueprint, abort, render_template, request
from app.repositories.catalog import (
    get_random_products,
    get_categories,
    get_category,
    get_products_by_category,
    get_product_by_id,
    get_product_images,
    search_products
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

@bp.get("/products/<int:product_id>")
def product(product_id):
    product = get_product_by_id(product_id)

    if product is None:
        abort(404)

    images = get_product_images(product_id)

    return render_template(
        "shop/product.html",
        product=product,
        images=images
    )

@bp.get("/search")
def search():
    query = request.args.get("q", "").strip()

    products = search_products(query) if query else []

    return render_template(
        "shop/search.html",
        products=products,
        query=query
    )