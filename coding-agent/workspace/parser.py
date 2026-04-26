"""
Recursive Descent Expression Parser
Supports: +, -, *, / and parentheses

Grammar (enforces standard operator precedence):
    expression  → term   ( ( '+' | '-' ) term   )*
    term        → factor ( ( '*' | '/' ) factor )*
    factor      → NUMBER | '(' expression ')' | ('+' | '-') factor

Each grammar rule maps to a method:
    parse_expression  – handles lowest-precedence ops (+, -)
    parse_term        – handles higher-precedence ops (*, /)
    parse_factor      – handles atoms: numbers, parenthesised sub-expressions,
                        and unary +/-
"""

from __future__ import annotations
import re
from dataclasses import dataclass
from typing import List, Optional


# ---------------------------------------------------------------------------
# Tokens
# ---------------------------------------------------------------------------

class TokenKind:
    NUMBER = "NUMBER"
    PLUS   = "PLUS"
    MINUS  = "MINUS"
    STAR   = "STAR"
    SLASH  = "SLASH"
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    EOF    = "EOF"


@dataclass
class Token:
    kind: str
    value: str          # raw text of the token
    pos: int            # character position in the source string

    def __repr__(self) -> str:
        return f"Token({self.kind}, {self.value!r}, pos={self.pos})"


# ---------------------------------------------------------------------------
# Lexer
# ---------------------------------------------------------------------------

_TOKEN_RE = re.compile(
    r"\s*(?:"
    r"(?P<NUMBER>\d+(?:\.\d+)?)"   # integer or decimal literal
    r"|(?P<PLUS>\+)"
    r"|(?P<MINUS>-)"
    r"|(?P<STAR>\*)"
    r"|(?P<SLASH>/)"
    r"|(?P<LPAREN>\()"
    r"|(?P<RPAREN>\))"
    r")\s*",
    re.ASCII,
)


def tokenize(source: str) -> List[Token]:
    """Convert *source* into a flat list of tokens (no whitespace tokens)."""
    tokens: List[Token] = []
    pos = 0
    while pos < len(source):
        # Skip pure whitespace between tokens
        ws = re.match(r"\s+", source[pos:])
        if ws:
            pos += ws.end()
            continue

        m = _TOKEN_RE.match(source, pos)
        if m is None:
            raise SyntaxError(
                f"Unexpected character {source[pos]!r} at position {pos}"
            )
        kind = m.lastgroup          # name of the matched group
        value = m.group(kind)
        tokens.append(Token(kind, value, pos))
        pos = m.end()

    tokens.append(Token(TokenKind.EOF, "", pos))
    return tokens


# ---------------------------------------------------------------------------
# AST nodes
# ---------------------------------------------------------------------------

@dataclass
class NumberNode:
    value: float

    def __repr__(self) -> str:
        return f"Number({self.value})"


@dataclass
class BinOpNode:
    op: str            # '+' | '-' | '*' | '/'
    left:  "ASTNode"
    right: "ASTNode"

    def __repr__(self) -> str:
        return f"BinOp({self.op!r}, {self.left!r}, {self.right!r})"


@dataclass
class UnaryOpNode:
    op: str            # '+' | '-'
    operand: "ASTNode"

    def __repr__(self) -> str:
        return f"UnaryOp({self.op!r}, {self.operand!r})"


ASTNode = NumberNode | BinOpNode | UnaryOpNode


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

class Parser:
    """
    Recursive-descent parser.

    Operator precedence (lowest → highest):
        1. + -          (left-associative, handled by parse_expression)
        2. * /          (left-associative, handled by parse_term)
        3. unary + -    (right-associative, handled by parse_factor)
        4. ( expr )     (grouping,          handled by parse_factor)
        5. number       (atom,              handled by parse_factor)
    """

    def __init__(self, tokens: List[Token]) -> None:
        self._tokens = tokens
        self._pos = 0

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _current(self) -> Token:
        return self._tokens[self._pos]

    def _peek(self) -> str:
        return self._tokens[self._pos].kind

    def _consume(self, expected_kind: Optional[str] = None) -> Token:
        """Return the current token and advance the cursor."""
        tok = self._tokens[self._pos]
        if expected_kind and tok.kind != expected_kind:
            raise SyntaxError(
                f"Expected {expected_kind} but got {tok.kind!r} "
                f"({tok.value!r}) at position {tok.pos}"
            )
        self._pos += 1
        return tok

    # ------------------------------------------------------------------
    # Grammar rules
    # ------------------------------------------------------------------

    def parse(self) -> ASTNode:
        """Entry point – parse a complete expression."""
        node = self._parse_expression()
        if self._peek() != TokenKind.EOF:
            tok = self._current()
            raise SyntaxError(
                f"Unexpected token {tok.value!r} at position {tok.pos}"
            )
        return node

    def _parse_expression(self) -> ASTNode:
        """
        expression → term ( ( '+' | '-' ) term )*
        Handles addition and subtraction (lowest precedence).
        """
        node = self._parse_term()

        while self._peek() in (TokenKind.PLUS, TokenKind.MINUS):
            op_tok = self._consume()
            right = self._parse_term()
            node = BinOpNode(op_tok.value, node, right)

        return node

    def _parse_term(self) -> ASTNode:
        """
        term → factor ( ( '*' | '/' ) factor )*
        Handles multiplication and division (medium precedence).
        """
        node = self._parse_factor()

        while self._peek() in (TokenKind.STAR, TokenKind.SLASH):
            op_tok = self._consume()
            right = self._parse_factor()
            node = BinOpNode(op_tok.value, node, right)

        return node

    def _parse_factor(self) -> ASTNode:
        """
        factor → NUMBER
               | '(' expression ')'
               | ('+' | '-') factor      ← unary operators
        Handles atoms and highest-precedence constructs.
        """
        tok = self._current()

        # --- unary + / - ---
        if tok.kind in (TokenKind.PLUS, TokenKind.MINUS):
            self._consume()
            operand = self._parse_factor()   # right-associative
            return UnaryOpNode(tok.value, operand)

        # --- grouped sub-expression ---
        if tok.kind == TokenKind.LPAREN:
            self._consume(TokenKind.LPAREN)
            node = self._parse_expression()
            self._consume(TokenKind.RPAREN)
            return node

        # --- numeric literal ---
        if tok.kind == TokenKind.NUMBER:
            self._consume()
            return NumberNode(float(tok.value))

        raise SyntaxError(
            f"Unexpected token {tok.kind!r} ({tok.value!r}) at position {tok.pos}"
        )


# ---------------------------------------------------------------------------
# Evaluator
# ---------------------------------------------------------------------------

def evaluate(node: ASTNode) -> float:
    """Walk the AST and compute the numeric result."""
    if isinstance(node, NumberNode):
        return node.value

    if isinstance(node, UnaryOpNode):
        val = evaluate(node.operand)
        return +val if node.op == "+" else -val

    if isinstance(node, BinOpNode):
        left  = evaluate(node.left)
        right = evaluate(node.right)
        if node.op == "+":
            return left + right
        if node.op == "-":
            return left - right
        if node.op == "*":
            return left * right
        if node.op == "/":
            if right == 0:
                raise ZeroDivisionError("Division by zero in expression")
            return left / right

    raise TypeError(f"Unknown AST node type: {type(node)}")


# ---------------------------------------------------------------------------
# Convenience wrapper
# ---------------------------------------------------------------------------

def parse(source: str) -> ASTNode:
    """Tokenise *source* and return the root AST node."""
    tokens = tokenize(source)
    return Parser(tokens).parse()


def calc(source: str) -> float:
    """Parse *source* and immediately evaluate it."""
    return evaluate(parse(source))


# ---------------------------------------------------------------------------
# Pretty-printer (bonus)
# ---------------------------------------------------------------------------

def pretty(node: ASTNode, indent: int = 0) -> str:
    """Return a human-readable tree representation of *node*."""
    pad = "  " * indent
    if isinstance(node, NumberNode):
        return f"{pad}Number({node.value})"
    if isinstance(node, UnaryOpNode):
        inner = pretty(node.operand, indent + 1)
        return f"{pad}UnaryOp({node.op!r})\n{inner}"
    if isinstance(node, BinOpNode):
        left  = pretty(node.left,  indent + 1)
        right = pretty(node.right, indent + 1)
        return f"{pad}BinOp({node.op!r})\n{left}\n{right}"
    return f"{pad}???"


# ---------------------------------------------------------------------------
# Quick demo (run this file directly)
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    demos = [
        "1 + 2",
        "10 - 3 - 2",
        "2 + 3 * 4",
        "(2 + 3) * 4",
        "100 / 5 / 4",
        "-3 + 4",
        "-(3 + 4) * 2",
        "2.5 * 4",
        "1 + 2 * 3 - 4 / 2",
        "((2 + 3) * (7 - 2)) / 5",
    ]
    for expr in demos:
        result = calc(expr)
        print(f"  {expr:35s} = {result}")
