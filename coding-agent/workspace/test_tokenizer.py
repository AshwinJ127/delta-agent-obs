"""
Comprehensive test-suite for tokenizer.py
==========================================
Covers:
  1.  Keywords
  2.  Identifiers
  3.  Operators  (including longest-match and the // ambiguity)
  4.  Integer literals  (decimal / hex / octal / binary)
  5.  Float literals    (decimal + scientific notation)
  6.  String literals   (escape sequences, unterminated)
  7.  Comments          (single-line // and block /* */)
  8.  Punctuation
  9.  Whitespace & newlines
  10. Position tracking (line & col)
  11. Unknown characters
  12. Integration / real-world snippets
"""

import pytest
from tokenizer import Token, TokenType, Tokenizer, pretty_print


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def tokens(src: str, **kwargs) -> list[Token]:
    return Tokenizer(src, **kwargs).tokenize()

def types(src: str, **kwargs) -> list[TokenType]:
    return [t.type for t in tokens(src, **kwargs)]

def values(src: str, **kwargs) -> list[str]:
    return [t.value for t in tokens(src, **kwargs)]


# ===========================================================================
# 1. KEYWORDS
# ===========================================================================

class TestKeywords:

    def test_single_keyword(self):
        toks = tokens("if")
        assert len(toks) == 1
        assert toks[0].type  == TokenType.KEYWORD
        assert toks[0].value == "if"

    def test_all_sample_keywords(self):
        kws = ["if", "else", "while", "for", "return", "class", "def",
               "True", "False", "None", "import", "and", "or", "not",
               "try", "except", "finally", "raise", "pass", "break",
               "continue", "in", "is", "lambda", "yield", "async", "await",
               "with", "global", "nonlocal", "let", "const", "var",
               "public", "private", "static", "void", "new", "delete"]
        for kw in kws:
            toks = tokens(kw)
            assert len(toks) == 1, f"Expected 1 token for keyword '{kw}'"
            assert toks[0].type == TokenType.KEYWORD, f"'{kw}' should be KEYWORD"

    def test_keyword_followed_by_identifier(self):
        toks = tokens("if condition")
        assert toks[0].type  == TokenType.KEYWORD
        assert toks[0].value == "if"
        assert toks[1].type  == TokenType.IDENTIFIER
        assert toks[1].value == "condition"

    def test_keyword_in_expression(self):
        toks = tokens("return x + 1")
        assert toks[0] == Token(TokenType.KEYWORD,    "return", 1, 1)
        assert toks[1] == Token(TokenType.IDENTIFIER, "x",      1, 8)
        assert toks[2] == Token(TokenType.OPERATOR,   "+",      1, 10)
        assert toks[3] == Token(TokenType.INTEGER,    "1",      1, 12)

    def test_keyword_case_sensitive(self):
        # 'IF' is not a keyword – it should be an IDENTIFIER
        toks = tokens("IF")
        assert toks[0].type == TokenType.IDENTIFIER

    def test_keyword_prefix_not_keyword(self):
        # 'iffy' contains 'if' but is not a keyword
        toks = tokens("iffy")
        assert toks[0].type  == TokenType.IDENTIFIER
        assert toks[0].value == "iffy"


# ===========================================================================
# 2. IDENTIFIERS
# ===========================================================================

class TestIdentifiers:

    def test_simple_identifier(self):
        toks = tokens("foo")
        assert toks[0].type  == TokenType.IDENTIFIER
        assert toks[0].value == "foo"

    def test_identifier_with_digits(self):
        toks = tokens("foo123")
        assert toks[0].type  == TokenType.IDENTIFIER
        assert toks[0].value == "foo123"

    def test_identifier_leading_underscore(self):
        toks = tokens("_private")
        assert toks[0].type  == TokenType.IDENTIFIER
        assert toks[0].value == "_private"

    def test_identifier_all_underscores(self):
        toks = tokens("__dunder__")
        assert toks[0].type  == TokenType.IDENTIFIER
        assert toks[0].value == "__dunder__"

    def test_identifier_mixed_case(self):
        toks = tokens("MyClass")
        assert toks[0].type  == TokenType.IDENTIFIER
        assert toks[0].value == "MyClass"

    def test_multiple_identifiers(self):
        assert values("a b c") == ["a", "b", "c"]
        assert all(t == TokenType.IDENTIFIER for t in types("a b c"))


# ===========================================================================
# 3. OPERATORS
# ===========================================================================

class TestOperators:

    def test_arithmetic_operators(self):
        for op in ["+", "-", "%"]:
            toks = tokens(op)
            assert toks[0].type  == TokenType.OPERATOR
            assert toks[0].value == op

    def test_multiply_operator(self):
        toks = tokens("a*b")
        assert toks[1].type  == TokenType.OPERATOR
        assert toks[1].value == "*"

    def test_divide_operator(self):
        # Single '/' is an operator (not a comment)
        toks = tokens("a/b")
        assert toks[1].type  == TokenType.OPERATOR
        assert toks[1].value == "/"

    def test_comparison_operators(self):
        for op in ["==", "!=", "<", ">", "<=", ">="]:
            toks = tokens(op)
            assert toks[0].type  == TokenType.OPERATOR, f"Failed for '{op}'"
            assert toks[0].value == op

    def test_logical_operators(self):
        for op in ["&&", "||", "!"]:
            toks = tokens(op)
            assert toks[0].type  == TokenType.OPERATOR
            assert toks[0].value == op

    def test_assignment_operators(self):
        for op in ["=", "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^="]:
            toks = tokens(op)
            assert toks[0].type  == TokenType.OPERATOR, f"Failed for '{op}'"
            assert toks[0].value == op

    def test_bitwise_operators(self):
        for op in ["&", "|", "^", "~", "<<", ">>"]:
            toks = tokens(op)
            assert toks[0].type  == TokenType.OPERATOR
            assert toks[0].value == op

    def test_increment_decrement(self):
        for op in ["++", "--"]:
            toks = tokens(op)
            assert toks[0].type  == TokenType.OPERATOR
            assert toks[0].value == op

    def test_arrow_operators(self):
        for op in ["->", "=>"]:
            toks = tokens(op)
            assert toks[0].type  == TokenType.OPERATOR
            assert toks[0].value == op

    def test_power_operator(self):
        toks = tokens("**")
        assert toks[0].type  == TokenType.OPERATOR
        assert toks[0].value == "**"

    def test_floor_division_as_operator(self):
        # '//' is treated as a comment by default; disable that behaviour
        toks = tokens("//", treat_slash_slash_as_comment=False)
        assert len(toks) == 1
        assert toks[0].type  == TokenType.OPERATOR
        assert toks[0].value == "//"

    def test_floor_division_in_expression(self):
        toks = tokens("a // b", treat_slash_slash_as_comment=False)
        assert values("a // b", treat_slash_slash_as_comment=False) == ["a", "//", "b"]

    def test_longest_match_shift_assign(self):
        # '<<=' should be a single OPERATOR, not '<' + '<' + '='
        toks = tokens("<<=")
        assert len(toks) == 1
        assert toks[0].type  == TokenType.OPERATOR
        assert toks[0].value == "<<="

    def test_longest_match_leq_vs_lt(self):
        # '<=' must win over '<'
        toks = tokens("<=")
        assert len(toks) == 1
        assert toks[0].value == "<="

    def test_operators_in_expression(self):
        assert values("a+b*c") == ["a", "+", "b", "*", "c"]


# ===========================================================================
# 4. INTEGER LITERALS
# ===========================================================================

class TestIntegers:

    def test_single_digit(self):
        toks = tokens("0")
        assert toks[0].type  == TokenType.INTEGER
        assert toks[0].value == "0"

    def test_multi_digit(self):
        toks = tokens("12345")
        assert toks[0].type  == TokenType.INTEGER
        assert toks[0].value == "12345"

    def test_hex_literal(self):
        toks = tokens("0xFF")
        assert toks[0].type  == TokenType.INTEGER
        assert toks[0].value == "0xFF"

    def test_octal_literal(self):
        toks = tokens("0o77")
        assert toks[0].type  == TokenType.INTEGER
        assert toks[0].value == "0o77"

    def test_binary_literal(self):
        toks = tokens("0b1010")
        assert toks[0].type  == TokenType.INTEGER
        assert toks[0].value == "0b1010"


# ===========================================================================
# 5. FLOAT LITERALS
# ===========================================================================

class TestFloats:

    def test_simple_float(self):
        toks = tokens("3.14")
        assert toks[0].type  == TokenType.FLOAT
        assert toks[0].value == "3.14"

    def test_float_leading_zero(self):
        toks = tokens("0.5")
        assert toks[0].type  == TokenType.FLOAT
        assert toks[0].value == "0.5"

    def test_float_no_leading_digit(self):
        # '.5' should tokenise as a FLOAT
        toks = tokens(".5")
        assert toks[0].type  == TokenType.FLOAT
        assert toks[0].value == ".5"

    def test_scientific_notation(self):
        toks = tokens("1e10")
        assert toks[0].type  == TokenType.FLOAT
        assert toks[0].value == "1e10"

    def test_scientific_notation_with_sign(self):
        for src in ["2.5e+3", "2.5e-3", "2.5E+3"]:
            toks = tokens(src)
            assert toks[0].type  == TokenType.FLOAT, f"Failed for '{src}'"
            assert toks[0].value == src

    def test_integer_not_float(self):
        toks = tokens("42")
        assert toks[0].type == TokenType.INTEGER


# ===========================================================================
# 6. STRING LITERALS
# ===========================================================================

class TestStrings:

    def test_double_quoted(self):
        toks = tokens('"hello"')
        assert toks[0].type  == TokenType.STRING
        assert toks[0].value == '"hello"'

    def test_single_quoted(self):
        toks = tokens("'world'")
        assert toks[0].type  == TokenType.STRING
        assert toks[0].value == "'world'"

    def test_empty_string(self):
        toks = tokens('""')
        assert toks[0].type  == TokenType.STRING
        assert toks[0].value == '""'

    def test_escaped_quote(self):
        toks = tokens(r'"say \"hi\""')
        assert toks[0].type  == TokenType.STRING

    def test_escaped_backslash(self):
        toks = tokens(r'"back\\slash"')
        assert toks[0].type  == TokenType.STRING

    def test_string_with_spaces(self):
        toks = tokens('"hello world"')
        assert toks[0].type  == TokenType.STRING
        assert toks[0].value == '"hello world"'

    def test_unterminated_string_does_not_crash(self):
        # Should not raise, just return a partial STRING token
        toks = tokens('"unterminated')
        assert toks[0].type == TokenType.STRING


# ===========================================================================
# 7. COMMENTS
# ===========================================================================

class TestComments:

    def test_single_line_comment_included(self):
        toks = tokens("// this is a comment", include_comments=True)
        assert toks[0].type  == TokenType.COMMENT
        assert toks[0].value == "// this is a comment"

    def test_single_line_comment_excludes_newline(self):
        toks = tokens(
            "// comment\nx",
            include_comments=True,
            include_newlines=True,
        )
        assert toks[0].type == TokenType.COMMENT
        assert toks[1].type == TokenType.NEWLINE
        assert toks[2].type == TokenType.IDENTIFIER

    def test_block_comment_included(self):
        toks = tokens("/* block */", include_comments=True)
        assert toks[0].type  == TokenType.COMMENT
        assert toks[0].value == "/* block */"

    def test_multiline_block_comment(self):
        src = "/* line1\nline2\n*/"
        toks = tokens(src, include_comments=True)
        assert toks[0].type == TokenType.COMMENT
        assert "line1" in toks[0].value
        assert "line2" in toks[0].value

    def test_comment_skipped_by_default(self):
        # Default: include_comments=False
        toks = tokens("// comment\nx")
        assert all(t.type != TokenType.COMMENT for t in toks)
        assert toks[0].type  == TokenType.IDENTIFIER
        assert toks[0].value == "x"

    def test_code_before_and_after_block_comment(self):
        toks = tokens("a /* skip */ b")
        idents = [t for t in toks if t.type == TokenType.IDENTIFIER]
        assert [t.value for t in idents] == ["a", "b"]

    def test_inline_comment_after_code(self):
        src = "x = 1 // set x\ny = 2"
        toks = tokens(src, include_comments=True)
        cmt = next(t for t in toks if t.type == TokenType.COMMENT)
        assert cmt.value == "// set x"


# ===========================================================================
# 8. PUNCTUATION
# ===========================================================================

class TestPunctuation:

    def test_all_punctuation_chars(self):
        for ch in "(){}[];,:":
            toks = tokens(ch)
            assert toks[0].type  == TokenType.PUNCTUATION, f"Failed for '{ch}'"
            assert toks[0].value == ch

    def test_punctuation_in_function_call(self):
        assert types("foo(a, b)") == [
            TokenType.IDENTIFIER,   # foo
            TokenType.PUNCTUATION,  # (
            TokenType.IDENTIFIER,   # a
            TokenType.PUNCTUATION,  # ,
            TokenType.IDENTIFIER,   # b
            TokenType.PUNCTUATION,  # )
        ]


# ===========================================================================
# 9. WHITESPACE & NEWLINES
# ===========================================================================

class TestWhitespaceAndNewlines:

    def test_whitespace_skipped_by_default(self):
        toks = tokens("a b")
        assert all(t.type != TokenType.WHITESPACE for t in toks)

    def test_whitespace_included(self):
        toks = tokens("a b", include_whitespace=True)
        assert toks[1].type  == TokenType.WHITESPACE
        assert toks[1].value == " "

    def test_multiple_spaces_one_token(self):
        toks = tokens("a   b", include_whitespace=True)
        ws = [t for t in toks if t.type == TokenType.WHITESPACE]
        assert len(ws) == 1
        assert ws[0].value == "   "

    def test_newlines_skipped_by_default(self):
        toks = tokens("a\nb")
        assert all(t.type != TokenType.NEWLINE for t in toks)

    def test_newlines_included(self):
        toks = tokens("a\nb", include_newlines=True)
        assert toks[1].type  == TokenType.NEWLINE
        assert toks[1].value == "\n"


# ===========================================================================
# 10. POSITION TRACKING (line & col)
# ===========================================================================

class TestPositionTracking:

    def test_first_token_position(self):
        toks = tokens("abc")
        assert toks[0].line == 1
        assert toks[0].col  == 1

    def test_column_advances(self):
        toks = tokens("a + b")
        assert toks[0].col == 1   # 'a'
        assert toks[1].col == 3   # '+'
        assert toks[2].col == 5   # 'b'

    def test_line_advances_on_newline(self):
        toks = tokens("a\nb", include_newlines=True)
        assert toks[0].line == 1  # 'a'
        assert toks[1].line == 1  # '\n'  (newline is on the line it ends)
        assert toks[2].line == 2  # 'b'

    def test_column_resets_after_newline(self):
        toks = tokens("a\nb")
        assert toks[0].line == 1 and toks[0].col == 1
        assert toks[1].line == 2 and toks[1].col == 1

    def test_multiline_positions(self):
        src = "x = 1\ny = 2"
        toks = tokens(src)
        y_tok = next(t for t in toks if t.value == "y")
        assert y_tok.line == 2
        assert y_tok.col  == 1

    def test_exact_positions_in_expression(self):
        # "return x + 1"
        #  123456789012
        toks = tokens("return x + 1")
        assert toks[0] == Token(TokenType.KEYWORD,    "return", 1,  1)
        assert toks[1] == Token(TokenType.IDENTIFIER, "x",      1,  8)
        assert toks[2] == Token(TokenType.OPERATOR,   "+",      1, 10)
        assert toks[3] == Token(TokenType.INTEGER,    "1",      1, 12)


# ===========================================================================
# 11. UNKNOWN CHARACTERS
# ===========================================================================

class TestUnknown:

    def test_unknown_character(self):
        toks = tokens("@")
        assert toks[0].type  == TokenType.UNKNOWN
        assert toks[0].value == "@"

    def test_unknown_does_not_stop_tokenisation(self):
        toks = tokens("a @ b")
        assert toks[0].value == "a"
        assert toks[1].type  == TokenType.UNKNOWN
        assert toks[2].value == "b"

    def test_dollar_sign_unknown(self):
        toks = tokens("$foo")
        assert toks[0].type  == TokenType.UNKNOWN
        assert toks[0].value == "$"
        assert toks[1].type  == TokenType.IDENTIFIER
        assert toks[1].value == "foo"


# ===========================================================================
# 12. INTEGRATION / REAL-WORLD SNIPPETS
# ===========================================================================

class TestIntegration:

    def test_simple_assignment(self):
        assert values("x = 42") == ["x", "=", "42"]
        assert types("x = 42")  == [
            TokenType.IDENTIFIER,
            TokenType.OPERATOR,
            TokenType.INTEGER,
        ]

    def test_if_statement(self):
        src = "if x > 0:"
        assert values(src) == ["if", "x", ">", "0", ":"]
        assert types(src)  == [
            TokenType.KEYWORD,
            TokenType.IDENTIFIER,
            TokenType.OPERATOR,
            TokenType.INTEGER,
            TokenType.PUNCTUATION,
        ]

    def test_function_definition(self):
        assert values("def add(a, b):") == [
            "def", "add", "(", "a", ",", "b", ")", ":"
        ]

    def test_while_loop(self):
        assert values("while i < 10:") == ["while", "i", "<", "10", ":"]

    def test_compound_assignment(self):
        toks = tokens("total += value")
        assert types("total += value") == [
            TokenType.IDENTIFIER,
            TokenType.OPERATOR,
            TokenType.IDENTIFIER,
        ]
        assert values("total += value")[1] == "+="

    def test_full_function_snippet(self):
        src = (
            "def factorial(n):\n"
            "    if n <= 1:\n"
            "        return 1\n"
            "    return n * factorial(n - 1)\n"
        )
        toks = tokens(src)
        kws = [t.value for t in toks if t.type == TokenType.KEYWORD]
        ops = [t.value for t in toks if t.type == TokenType.OPERATOR]
        assert "def"    in kws
        assert "if"     in kws
        assert "return" in kws
        assert "<="     in ops
        assert "*"      in ops
        assert "-"      in ops

    def test_class_snippet(self):
        src = "class Foo(Bar):\n    pass\n"
        toks = tokens(src)
        assert toks[0].type  == TokenType.KEYWORD
        assert toks[0].value == "class"
        assert toks[1].type  == TokenType.IDENTIFIER
        assert toks[1].value == "Foo"

    def test_string_in_expression(self):
        src = 'name = "Alice"'
        toks = tokens(src)
        assert toks[2].type  == TokenType.STRING
        assert toks[2].value == '"Alice"'

    def test_float_in_expression(self):
        src = "pi = 3.14159"
        toks = tokens(src)
        assert toks[2].type  == TokenType.FLOAT
        assert toks[2].value == "3.14159"

    def test_hex_in_assignment(self):
        src = "mask = 0xFF00"
        toks = tokens(src)
        assert toks[2].type  == TokenType.INTEGER
        assert toks[2].value == "0xFF00"

    def test_chained_comparison(self):
        src = "0 <= x && x < 100"
        assert types(src) == [
            TokenType.INTEGER,
            TokenType.OPERATOR,
            TokenType.IDENTIFIER,
            TokenType.OPERATOR,
            TokenType.IDENTIFIER,
            TokenType.OPERATOR,
            TokenType.INTEGER,
        ]

    def test_block_comment_in_code(self):
        assert values("a = /* ignored */ 5") == ["a", "=", "5"]

    def test_empty_source(self):
        assert tokens("") == []

    def test_only_whitespace(self):
        assert tokens("   \t  ") == []

    def test_iterator_protocol(self):
        result = list(Tokenizer("x + 1"))
        assert len(result) == 3

    def test_tokenize_twice_same_result(self):
        """Calling tokenize() twice must return identical results."""
        t = Tokenizer("a = 1")
        assert t.tokenize() == t.tokenize()

    def test_pretty_print_does_not_crash(self, capsys):
        toks = tokens("x = 1 + y")
        pretty_print(toks)
        out = capsys.readouterr().out
        assert "IDENTIFIER" in out
        assert "OPERATOR"   in out
        assert "INTEGER"    in out

    def test_multiline_program(self):
        src = (
            "class Counter:\n"
            "    def __init__(self, start=0):\n"
            "        self.count = start\n"
            "\n"
            "    def increment(self):\n"
            "        self.count += 1\n"
            "        return self.count\n"
        )
        toks = tokens(src)
        # Spot-check: first token is 'class'
        assert toks[0] == Token(TokenType.KEYWORD, "class", 1, 1)
        # All tokens must have sane positions
        for t in toks:
            assert t.line >= 1
            assert t.col  >= 1

    def test_nested_calls(self):
        src = "print(max(a, b))"
        v = values(src)
        assert v == ["print", "(", "max", "(", "a", ",", "b", ")", ")"]

    def test_boolean_expression(self):
        src = "x == True and y != False"
        v = values(src)
        assert v == ["x", "==", "True", "and", "y", "!=", "False"]
        kws = [t.value for t in tokens(src) if t.type == TokenType.KEYWORD]
        assert "True"  in kws
        assert "False" in kws
        assert "and"   in kws
