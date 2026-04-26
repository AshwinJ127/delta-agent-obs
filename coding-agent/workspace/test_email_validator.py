import unittest
from email_validator import validate_email


class TestValidEmails(unittest.TestCase):
    """Tests for email addresses that SHOULD be considered valid."""

    def test_simple_email(self):
        self.assertTrue(validate_email("user@example.com"))

    def test_email_with_subdomain(self):
        self.assertTrue(validate_email("user@mail.example.com"))

    def test_email_with_dots_in_local(self):
        self.assertTrue(validate_email("first.last@example.com"))

    def test_email_with_plus_in_local(self):
        self.assertTrue(validate_email("user+tag@example.com"))

    def test_email_with_underscore_in_local(self):
        self.assertTrue(validate_email("user_name@example.com"))

    def test_email_with_percent_in_local(self):
        self.assertTrue(validate_email("user%work@example.com"))

    def test_email_with_hyphen_in_local(self):
        self.assertTrue(validate_email("user-name@example.com"))

    def test_email_with_numbers_in_local(self):
        self.assertTrue(validate_email("user123@example.com"))

    def test_email_with_hyphen_in_domain(self):
        self.assertTrue(validate_email("user@my-domain.com"))

    def test_email_with_long_tld(self):
        self.assertTrue(validate_email("user@example.travel"))

    def test_email_with_two_char_tld(self):
        self.assertTrue(validate_email("user@example.uk"))

    def test_email_with_uppercase(self):
        self.assertTrue(validate_email("User@Example.COM"))

    def test_email_with_numeric_domain(self):
        self.assertTrue(validate_email("user@123domain.com"))

    def test_email_with_leading_trailing_spaces(self):
        # strip() is applied inside validate_email
        self.assertTrue(validate_email("  user@example.com  "))

    def test_email_with_deep_subdomain(self):
        self.assertTrue(validate_email("user@a.b.c.example.com"))


class TestInvalidEmails(unittest.TestCase):
    """Tests for email addresses that SHOULD be considered invalid."""

    def test_missing_at_symbol(self):
        self.assertFalse(validate_email("userexample.com"))

    def test_missing_domain(self):
        self.assertFalse(validate_email("user@"))

    def test_missing_local_part(self):
        self.assertFalse(validate_email("@example.com"))

    def test_missing_tld(self):
        self.assertFalse(validate_email("user@example"))

    def test_tld_too_short(self):
        self.assertFalse(validate_email("user@example.c"))

    def test_double_at_symbol(self):
        self.assertFalse(validate_email("user@@example.com"))

    def test_spaces_in_email(self):
        self.assertFalse(validate_email("us er@example.com"))

    def test_missing_dot_before_tld(self):
        self.assertFalse(validate_email("user@examplecom"))

    def test_tld_with_digits(self):
        self.assertFalse(validate_email("user@example.c0m"))

    def test_empty_string(self):
        self.assertFalse(validate_email(""))

    def test_only_at_symbol(self):
        self.assertFalse(validate_email("@"))

    def test_non_string_integer(self):
        self.assertFalse(validate_email(12345))

    def test_non_string_none(self):
        self.assertFalse(validate_email(None))

    def test_non_string_list(self):
        self.assertFalse(validate_email(["user@example.com"]))

    def test_trailing_dot_in_domain(self):
        self.assertFalse(validate_email("user@example.com."))

    def test_special_chars_in_domain(self):
        self.assertFalse(validate_email("user@exa!mple.com"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
