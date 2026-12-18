"""Customer account operations: delivery addresses.

The customer_id always comes from the session, passed in by the route.
It is never read from the submitted form.

AI assistance (CS50x): written with Claude (Anthropic), reviewed by the developer.
"""

from app.db import get_db
from app.repositories import addresses

# Field name: (maximum length, required).
ADDRESS_FIELDS = {
    "label": (50, True),
    "country": (60, True),
    "city": (80, True),
    "street": (120, True),
    "building": (20, True),
    "apartment": (20, False),
    "postal_code": (20, False),
}

REQUIRED_MESSAGES = {
    "label": "Enter a name for this address, for example Home.",
    "country": "Enter a country.",
    "city": "Enter a city.",
    "street": "Enter a street.",
    "building": "Enter a building number.",
}


def list_addresses(customer_id):
    """Return the customer's saved addresses."""
    return addresses.list_addresses(customer_id)


def add_address(customer_id, form):
    """Validate and save a new address. Return (errors, values)."""
    values, errors = _clean_address(form)

    if not errors:
        with get_db():
            addresses.insert_address(customer_id, values)

    return errors, values


def update_address(customer_id, address_id, form):
    """Validate and update an address of the customer.

    Return (found, errors, values). found is False when the address does not
    exist or belongs to another customer; nothing is changed then.
    """
    values, errors = _clean_address(form)

    if errors:
        # Report a foreign or missing address as "not found" even when the
        # form is invalid, so errors never reveal another customer's data.
        found = any(row["id"] == address_id for row in list_addresses(customer_id))
        return found, errors, values

    with get_db():
        changed = addresses.update_address(address_id, customer_id, values)

    return changed == 1, {}, values


def delete_address(customer_id, address_id):
    """Delete an address of the customer. Return False if it was not found."""
    with get_db():
        deleted = addresses.delete_address(address_id, customer_id)

    return deleted == 1


def _clean_address(form):
    """Normalize the address form and return (values, errors).

    Empty optional fields become None, which is stored as NULL.
    """
    values = {}
    errors = {}

    for field, (max_length, required) in ADDRESS_FIELDS.items():
        value = form.get(field, "").strip()

        if not value:
            if required:
                errors[field] = REQUIRED_MESSAGES[field]
            value = None
        elif len(value) > max_length:
            errors[field] = f"Use at most {max_length} characters."

        values[field] = value

    return values, errors
