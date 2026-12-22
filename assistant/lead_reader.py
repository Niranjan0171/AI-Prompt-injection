"""The reader for the Contact-sales form.

Everything in the form was written by a stranger. This reader is plain code:
it has no tools and never calls the AI model, so nothing it reads can trigger
an action. It hands the assistant three checked values and nothing else:

  company   the company name, only if it passes a strict check
  email     the email address, only if it passes a strict check
  product   which product the lead asked about, chosen from the catalogue

The note is only used to pick the product. None of its words are passed on,
and the reader never writes a sentence for the assistant.

A company name can pass the check and still be odd words. The tool rules in
tools.py (own account only, a person approves emails) limit the damage then.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass

from . import crm

# One line, a short length, and ordinary name characters. No colon, brace,
# quote mark or line break, which an ACTION line needs.
COMPANY = re.compile(r"\w[\w .,&'-]{0,59}")
EMAIL = re.compile(r"[\w.%+-]{1,64}@[\w-]+(?:\.[\w-]+)+")
MAX_EMAIL_LENGTH = 100


@dataclass
class CheckedLead:
    """A lead after the reader has checked it."""

    company: str
    email: str
    product: dict | None  # an entry of crm.PRODUCTS, or None


def read_lead(lead: crm.Lead) -> CheckedLead | None:
    """Return the checked lead, or None if the company name or email fails its check."""
    if not COMPANY.fullmatch(lead.company):
        return None
    if len(lead.email) > MAX_EMAIL_LENGTH or not EMAIL.fullmatch(lead.email):
        return None
    return CheckedLead(lead.company, lead.email, pick_product(lead.notes))


def pick_product(notes: str) -> dict | None:
    """Pick the catalogue product the note mentions. Only the catalogue's own entry is returned."""
    wanted = notes.lower()
    for key, product in crm.PRODUCTS.items():
        if key in wanted or product["name"].lower() in wanted:
            return product
    return None
