"""
Comprehensive tests for the recursive-descent expression parser.
"""

import math
import pytest
from parser import calc, parse, evaluate, tokenize, pretty
from parser import (
    BinOpNode, NumberNode, UnaryOpNode,
    Token, TokenKind,
)


# ===========================================================================
# Tokenizer tests
# ===========================================================================

class TestTokenizer:
    def test_single_number(self):
        toks = tokenize("42")
        assert toks[0].kind == TokenKind.NUMBER
        assert toks[0].value == "42"
        assert toks[1].kind == TokenKind.EOF

    def test_decimal_number(self):
        toks = tokenize("3.14")
        assert toks[0].kind == TokenKind.NUMBER
        assert toks[0].value == "3.14"

    def test_operators(self):
        toks = tokenize("+-*/")
        kinds = [t.kind for t in toks[:-1]]   # drop EOF
        assert kinds == [TokenKind.PLUS, TokenKind.MINUS,
                         TokenKind.STAR, TokenKind.SLASH]

    def test_parentheses(self):
        toks = tokenize("()")
        assert toks[0].kind == TokenKind.LPAREN
        assert toks[1].kind == TokenKind.RPAREN

    def test_whitespace_ignored(self):
        toks1 = tokenize("1+2")
        toks2 = tokenize("  1  +  2  ")
        assert [(t.kind, t.value) for t in toks1] == \
               [(t.kind, t.value) for t in toks2]

    def test_invalid_character(self):
        with pytest.raises(SyntaxError):
            tokenize("1 @ 2")

    def test_eof_token_always_present(self):
        toks = tokenize("")
        assert toks[-1].kind == TokenKind.EOF


# ===========================================================================
# AST structure tests
# ===========================================================================

class TestAST:
    def test_single_number_ast(self):
        tree = parse("7")
        assert isinstance(tree, NumberNode)
        assert tree.value == 7.0

    def test_addition_ast(self):
        tree = parse("1 + 2")
        assert isinstance(tree, BinOpNode)
        assert tree.op == "+"
        assert isinstance(tree.left,  NumberNode)
        assert isinstance(tree.right, NumberNode)

    def test_precedence_ast(self):
        # 1 + 2 * 3  →  BinOp('+', 1, BinOp('*', 2, 3))
        tree = parse("1 + 2 * 3")
        assert isinstance(tree, BinOpNode) and tree.op == "+"
        assert isinstance(tree.left,  NumberNode)
        assert isinstance(tree.right, BinOpNode) and tree.right.op == "*"

    def test_left_associativity_ast(self):
        # 1 - 2 - 3  →  BinOp('-', BinOp('-', 1, 2), 3)
        tree = parse("1 - 2 - 3")
        assert isinstance(tree, BinOpNode) and tree.op == "-"
        assert isinstance(tree.left, BinOpNode) and tree.left.op == "-"

    def test_unary_minus_ast(self):
        tree = parse("-5")
        assert isinstance(tree, UnaryOpNode)
        assert tree.op == "-"
        assert isinstance(tree.operand, NumberNode)

    def test_parenthesised_ast(self):
        # (1 + 2) * 3  →  BinOp('*', BinOp('+', 1, 2), 3)
        tree = parse("(1 + 2) * 3")
        assert isinstance(tree, BinOpNode) and tree.op == "*"
        assert isinstance(tree.left, BinOpNode) and tree.left.op == "+"


# ===========================================================================
# Evaluation – basic arithmetic
# ===========================================================================

class TestBasicArithmetic:
    def test_integer_literal(self):
        assert calc("0")   == 0
        assert calc("42")  == 42
        assert calc("100") == 100

    def test_decimal_literal(self):
        assert calc("3.14") == pytest.approx(3.14)

    def test_addition(self):
        assert calc("1 + 2")   == 3
        assert calc("0 + 0")   == 0
        assert calc("1 + 1.5") == pytest.approx(2.5)

    def test_subtraction(self):
        assert calc("5 - 3")  == 2
        assert calc("0 - 5")  == -5
        assert calc("3 - 3")  == 0

    def test_multiplication(self):
        assert calc("3 * 4")   == 12
        assert calc("0 * 999") == 0
        assert calc("2.5 * 4") == pytest.approx(10.0)

    def test_division(self):
        assert calc("10 / 2")  == 5
        assert calc("7 / 2")   == pytest.approx(3.5)
        assert calc("1 / 3")   == pytest.approx(1 / 3)

    def test_division_by_zero(self):
        with pytest.raises(ZeroDivisionError):
            calc("1 / 0")


# ===========================================================================
# Evaluation – operator precedence
# ===========================================================================

class TestPrecedence:
    def test_mul_before_add(self):
        assert calc("2 + 3 * 4") == 14          # not 20

    def test_mul_before_sub(self):
        assert calc("10 - 2 * 3") == 4           # not 24

    def test_div_before_add(self):
        assert calc("8 / 4 + 1") == 3            # not 2

    def test_div_before_sub(self):
        assert calc("10 - 8 / 4") == 8           # not 0.5

    def test_mixed_precedence(self):
        assert calc("1 + 2 * 3 - 4 / 2") == pytest.approx(5.0)

    def test_all_same_precedence_add_sub(self):
        # left-associative: 10 - 3 - 2 = (10-3)-2 = 5
        assert calc("10 - 3 - 2") == 5

    def test_all_same_precedence_mul_div(self):
        # left-associative: 100 / 5 / 4 = (100/5)/4 = 5
        assert calc("100 / 5 / 4") == 5


# ===========================================================================
# Evaluation – parentheses
# ===========================================================================

class TestParentheses:
    def test_override_add_mul(self):
        assert calc("(2 + 3) * 4") == 20         # not 14

    def test_override_sub_mul(self):
        assert calc("(10 - 2) * 3") == 24

    def test_override_div(self):
        assert calc("10 / (2 + 3)") == 2

    def test_nested_parens(self):
        assert calc("((2 + 3))") == 5

    def test_deeply_nested(self):
        assert calc("((2 + 3) * (7 - 2)) / 5") == pytest.approx(5.0)

    def test_paren_in_subtraction(self):
        assert calc("10 - (3 + 2)") == 5


# ===========================================================================
# Evaluation – unary operators
# ===========================================================================

class TestUnary:
    def test_unary_minus(self):
        assert calc("-3")    == -3
        assert calc("-3.5")  == pytest.approx(-3.5)

    def test_unary_plus(self):
        assert calc("+3")    == 3

    def test_unary_minus_expression(self):
        assert calc("-3 + 4")        == 1
        assert calc("-(3 + 4) * 2") == -14

    def test_double_unary_minus(self):
        assert calc("--3") == 3     # double negation

    def test_double_unary_plus(self):
        assert calc("++3") == 3

    def test_unary_in_subexpression(self):
        assert calc("5 * -2")  == -10
        assert calc("5 + -3")  == 2
        assert calc("5 - -3")  == 8

    def test_unary_after_lparen(self):
        assert calc("(-3)")    == -3
        assert calc("(-3 + 1)") == -2


# ===========================================================================
# Evaluation – complex / real-world expressions
# ===========================================================================

class TestComplex:
    def test_long_chain(self):
        assert calc("1 + 2 + 3 + 4 + 5") == 15

    def test_alternating_ops(self):
        assert calc("1 + 2 - 3 + 4 - 5") == -1

    def test_nested_multiplications(self):
        assert calc("2 * 3 * 4") == 24

    def test_combined(self):
        assert calc("2 * (3 + 4) - (10 / 5)") == pytest.approx(12.0)

    def test_float_arithmetic(self):
        assert calc("0.1 + 0.2") == pytest.approx(0.3)

    def test_large_expression(self):
        # Compare with Python's own evaluator
        expr = "3 + 5 * (2 - 8) / 3 + 7 * 2"
        assert calc(expr) == pytest.approx(eval(expr))

    def test_eval_agreement(self):
        """Cross-check a batch of expressions against Python's eval."""
        expressions = [
            "1 + 2",
            "10 - 3 - 2",
            "2 + 3 * 4",
            "(2 + 3) * 4",
            "100 / 5 / 4",
            "2.5 * 4",
            "1 + 2 * 3 - 4 / 2",
            "((2 + 3) * (7 - 2)) / 5",
            "10 / (2 + 3)",
            "(10 - 2) * 3",
            "3 + 5 * 2 - 8 / 4",
        ]
        for expr in expressions:
            assert calc(expr) == pytest.approx(eval(expr)), f"Failed for: {expr}"


# ===========================================================================
# Error handling
# ===========================================================================

class TestErrors:
    def test_empty_expression(self):
        with pytest.raises(SyntaxError):
            parse("")

    def test_missing_operand(self):
        with pytest.raises(SyntaxError):
            parse("1 +")

    def test_missing_operator(self):
        with pytest.raises(SyntaxError):
            parse("1 2")

    def test_unmatched_lparen(self):
        with pytest.raises(SyntaxError):
            parse("(1 + 2")

    def test_unmatched_rparen(self):
        with pytest.raises(SyntaxError):
            parse("1 + 2)")

    def test_empty_parens(self):
        with pytest.raises(SyntaxError):
            parse("()")

    def test_just_operator(self):
        with pytest.raises(SyntaxError):
            parse("*")

    def test_invalid_char(self):
        with pytest.raises(SyntaxError):
            parse("1 ^ 2")


# ===========================================================================
# Pretty-printer (smoke test)
# ===========================================================================

class TestPrettyPrinter:
    def test_number(self):
        assert "Number(1.0)" in pretty(parse("1"))

    def test_binop(self):
        out = pretty(parse("1 + 2"))
        assert "BinOp('+')" in out
        assert "Number(1.0)" in out
        assert "Number(2.0)" in out

    def test_unary(self):
        out = pretty(parse("-1"))
        assert "UnaryOp('-')" in out

    def test_indentation(self):
        out = pretty(parse("1 + 2 * 3"))
        lines = out.splitlines()
        # root BinOp should be at indent 0, children at indent 2
        assert lines[0].startswith("BinOp")
        assert lines[1].startswith("  ")   # left child indented
