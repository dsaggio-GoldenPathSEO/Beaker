"""
sanitize_email — Validate and sanitize email addresses before saving.

Returns empty string for placeholders, garbage, or invalid formats.
Safe to call on any value (None, empty, string, etc.).
"""
import re

# Loose but effective: must have exactly one @, a domain with a dot, and no spaces
VALID_EMAIL_RE = re.compile(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$')

# Known placeholder patterns (case-insensitive, trimmed)
PLACEHOLDER_PATTERNS = [
    r'^\[?email\]?$',
    r'^\[?e-mail\]?$',
    r'^\[?your email(?: address)?\]?$',
    r'^\[?email address\]?$',
    r'^no[ -]?email',
    r'^n/?a$',
    r'^none$',
    r'^test@test\.com$',
    r'^test@example\.com$',
    r'^user@domain\.com$',
    r'^@$',
    r'^\[?@\]?$',
]

PLACEHOLDER_RES = [re.compile(p, re.IGNORECASE) for p in PLACEHOLDER_PATTERNS]


def sanitize_email(value):
    """
    Sanitize an email value.

    Args:
        value: Any value (None, string, etc.)

    Returns:
        An empty string if the value is a placeholder, garbage, or invalid.
        The trimmed/original string if it appears to be a real email.
    """
    if value is None:
        return ''

    email = str(value).strip()
    if not email:
        return ''

    # Check for placeholder patterns
    for pattern in PLACEHOLDER_RES:
        if pattern.match(email):
            return ''

    # Check regex validity
    if VALID_EMAIL_RE.match(email):
        return email

    # If it has an @ sign but doesn't match the regex (e.g., weird chars),
    # keep it if it passes a looser check (has @, has a dot after @)
    if '@' in email:
        local, at, domain = email.partition('@')
        if domain and '.' in domain and local and len(local) >= 1:
            # Has @ with something on both sides and a dot in domain — likely real
            return email

    # Everything else is garbage
    return ''