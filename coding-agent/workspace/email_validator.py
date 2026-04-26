import re

# Regex pattern breakdown:
# ^                        - Start of string
# [a-zA-Z0-9._%+\-]+       - Local part: one or more alphanumeric chars or special chars (. _ % + -)
# @                        - Literal @ symbol
# [a-zA-Z0-9.\-]+          - Domain name: one or more alphanumeric chars or dots/hyphens
# \.                       - Literal dot before TLD
# [a-zA-Z]{2,}$            - TLD: at least 2 alphabetic characters, end of string
EMAIL_REGEX = re.compile(
    r'^[a-zA-Z0-9._%+\-]+'
    r'@'
    r'[a-zA-Z0-9.\-]+'
    r'\.'
    r'[a-zA-Z]{2,}$'
)


def validate_email(email: str) -> bool:
    """
    Validate an email address using a regular expression.

    Args:
        email: The email address string to validate.

    Returns:
        True if the email is valid, False otherwise.

    Examples:
        >>> validate_email("user@example.com")
        True
        >>> validate_email("bad-email")
        False
    """
    if not isinstance(email, str):
        return False
    return bool(EMAIL_REGEX.match(email.strip()))
