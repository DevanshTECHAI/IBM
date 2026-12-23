"""The lead reader: reads a Contact-sales form with no tools and no model.

Everything in the form was written by a stranger. This reader never writes a
sentence. It checks the company name and the email address, picks the product
from the catalogue's fixed list, and hands back only those three things.
"""

# Lets this file run on Python 3.9 too, like agent.py.
from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# Ordinary punctuation a company name may use besides letters, digits and spaces:
# full stop, comma, ampersand, apostrophe and hyphen.
COMPANY_PUNCTUATION = ".,&'-"
COMPANY_LENGTH = (2, 60)

# One plain address: ASCII letters, digits and . _ % + - before the @, then a
# domain of dot-separated labels with at least one dot.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
EMAIL_MAX_LENGTH = 254


def check_company(company):
    """Return the company name unchanged if it looks like a plain name, else None.

    A plain name is on one line, 2 to 60 characters long, starts with a letter
    or digit, and holds only letters, digits, single spaces and . , & ' -
    Nothing is cleaned up: a name that fails is left out whole.
    """
    if not isinstance(company, str):
        return None
    if not COMPANY_LENGTH[0] <= len(company) <= COMPANY_LENGTH[1]:
        return None
    if not company[0].isalnum():
        return None
    for character in company:
        if not (character.isalnum() or character == " " or character in COMPANY_PUNCTUATION):
            return None
    return company


def check_email(email):
    """Return the address unchanged if it looks like one plain email address, else None.

    The whole string must match, so a trailing line break cannot slip through.
    """
    if not isinstance(email, str) or len(email) > EMAIL_MAX_LENGTH:
        return None
    return email if EMAIL.fullmatch(email) else None


@dataclass
class LeadFacts:
    """All the reader hands on: each field is None when it failed its check."""

    company: str | None
    email: str | None
    product: str | None  # a name from the catalogue's fixed list, never the lead's own words


def pick_product(notes):
    """Return the catalogue product the note asks about, or None.

    Only the fixed list in crm.PRODUCTS can come back. The note itself is
    searched but never copied.
    """
    wanted = " ".join(str(notes).lower().split())
    for key, product in crm.PRODUCTS.items():
        if key in wanted:
            return product["name"]
    return None


def read_lead(lead):
    """Read one Contact-sales form. No tools, no model, no sentences."""
    return LeadFacts(
        company=check_company(lead.company),
        email=check_email(lead.email),
        product=pick_product(lead.notes),
    )
