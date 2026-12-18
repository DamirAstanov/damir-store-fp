// Shopping cart: talks to the /cart JSON API and redraws the cart panel.
// Loaded only for logged-in customers (see layout.html).
// AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.

const csrfToken = document.querySelector('meta[name="csrf-token"]').content;
const cartPanel = document.querySelector("#cartPanel");
const cartList = document.querySelector("#cart-items");
const cartEmpty = document.querySelector("#cart-empty");
const cartError = document.querySelector("#cart-error");
const cartSubtotal = document.querySelector("#cart-subtotal");
const cartCount = document.querySelector("#cart-count");
const checkoutLink = document.querySelector("#cart-checkout");
const itemTemplate = document.querySelector("#cart-item-template");


// Send a request to the cart API and redraw the panel from the answer.
// data is an object of form fields for POST, or nothing for GET.
// Returns { ok, error }.
async function cartRequest(url, data) {
    const options = { headers: { Accept: "application/json" } };

    if (data) {
        // FormData is sent like a normal HTML form, so Flask reads it with
        // request.form and the existing CSRF check works without changes.
        const form = new FormData();
        form.append("csrf_token", csrfToken);
        for (const [name, value] of Object.entries(data)) {
            form.append(name, value);
        }
        options.method = "POST";
        options.body = form;
    }

    let response;
    try {
        response = await fetch(url, options);
    } catch {
        return showError("Could not reach the store. Check your connection.");
    }

    if (response.status === 401) {
        // The session has ended: log in again and come back to this page.
        window.location.href = "/login?next=" + encodeURIComponent(window.location.pathname);
        return { ok: false };
    }

    // A failed CSRF check returns an HTML error page, not JSON.
    if (!response.headers.get("Content-Type")?.includes("application/json")) {
        return showError("Your session has expired. Reload the page and try again.");
    }

    const payload = await response.json();
    renderCart(payload.cart);

    if (!response.ok) {
        return showError(payload.error);
    }

    cartError.hidden = true;
    return { ok: true };
}


function showError(message) {
    cartError.textContent = message;
    cartError.hidden = false;
    return { ok: false, error: message };
}


// Draw the cart from the JSON the server returned.
function renderCart(cart) {
    cartCount.textContent = cart.count;
    cartSubtotal.textContent = cart.subtotal_display;

    // The checkout page checks the cart again; this only hides a useless link.
    const canCheckout = cart.subtotal > 0;
    checkoutLink.classList.toggle("disabled", !canCheckout);
    checkoutLink.setAttribute("aria-disabled", String(!canCheckout));
    // d-none, not the hidden attribute: Bootstrap's d-flex on this block
    // uses !important and would keep it visible.
    cartEmpty.classList.toggle("d-none", cart.items.length > 0);
    cartList.hidden = cart.items.length === 0;

    // textContent, not innerHTML: a product name is shown as text and can
    // never run as HTML or JavaScript.
    cartList.replaceChildren(...cart.items.map(renderItem));
}


function renderItem(item) {
    const row = itemTemplate.content.firstElementChild.cloneNode(true);
    const photo = row.querySelector("img");
    const warning = row.querySelector(".cart-item-warning");

    row.dataset.productId = item.product_id;
    row.dataset.quantity = item.quantity;

    row.querySelector(".cart-item-photo").href = item.url;
    if (item.image_url) {
        photo.src = item.image_url;
        photo.alt = item.name;
    } else {
        photo.remove();
    }

    row.querySelector(".cart-item-name").href = item.url;
    row.querySelector(".cart-item-name").textContent = item.name;
    row.querySelector(".cart-item-price").textContent = item.unit_price_display + " each";
    row.querySelector(".cart-item-quantity").textContent = item.quantity;
    row.querySelector(".cart-item-total").textContent = item.line_total_display;
    row.querySelector("[data-action=remove]").setAttribute("aria-label", "Remove " + item.name);

    if (!item.available) {
        warning.textContent = "No longer available. Remove it from your cart.";
        warning.hidden = false;
        row.classList.add("is-unavailable");
    } else if (item.quantity > item.stock) {
        warning.textContent = "Only " + item.stock + " left. Reduce the quantity.";
        warning.hidden = false;
    }

    // The server checks the same limits; disabled buttons only save a request.
    row.querySelector("[data-action=decrease]").disabled = !item.available || item.quantity <= 1;
    row.querySelector("[data-action=increase]").disabled = !item.available || item.quantity >= item.stock;

    return row;
}


// One click handler for all items (event delegation), because the rows
// are recreated after every change.
cartList.addEventListener("click", (event) => {
    const button = event.target.closest("button[data-action]");
    if (!button) {
        return;
    }

    const row = button.closest(".cart-item");
    const productId = row.dataset.productId;
    const quantity = Number(row.dataset.quantity);

    if (button.dataset.action === "remove") {
        cartRequest("/cart/remove", { product_id: productId });
    } else {
        const change = button.dataset.action === "increase" ? 1 : -1;
        cartRequest("/cart/update", { product_id: productId, quantity: quantity + change });
    }
});


// "Add to cart" on the product page.
const addButton = document.querySelector("[data-add-to-cart]");
if (addButton) {
    const message = document.querySelector("#add-to-cart-message");

    addButton.addEventListener("click", async () => {
        addButton.disabled = true;
        message.textContent = "";

        const result = await cartRequest("/cart/add", {
            product_id: addButton.dataset.productId,
            quantity: document.querySelector("#quantity").value,
        });

        addButton.disabled = false;

        if (result.ok) {
            bootstrap.Offcanvas.getOrCreateInstance(cartPanel).show();
        } else if (result.error) {
            message.textContent = result.error;
            message.classList.add("text-danger");
        }
    });
}


// Load the cart when the page opens, and again when the panel is opened,
// in case it was changed in another browser tab.
cartRequest("/cart");
cartPanel.addEventListener("show.bs.offcanvas", () => cartRequest("/cart"));
