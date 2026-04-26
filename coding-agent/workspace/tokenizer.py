"""
Basic Tokenizer
===============
Splits source code into a stream of typed tokens:
  - KEYWORD       – reserved words (if, else, while, …)
  - IDENTIFIER    – variable / function names
  - INTEGER       – whole-number literals (decimal, hex, octal, binary)
  - FLOAT         – floating-point literals (decimal + scientific notation)
  - STRING        – single- or double-quoted string literals
  - OPERATOR      – arithmetic, comparison, logical, bitwise, and assignment operators
  - PUNCTUATION   – brackets, braces, parentheses, comma, semicolon, colon
  - COMMENT       – single-line (//) and multi-line (/* … */) comments
  - NEWLINE       – line breaks (useful for line-sensitive grammars)
  - WHITESPACE    – spaces / tabs (emitted only when include_whitespace=True)
  - UNKNOWN       – any character that does not match a known pattern

Design notes
------------
* Operators are matched **longest-first** so that ``<<=`` beats ``<<`` and
  ``<=`` beats ``<``.
* The operator scan runs **before** the comment scan.  This means ``**`` and
  ``//`` are always recognised as operators first; the comment scanner is only
  reached when the caller sets ``include_comments=True`` *and* the ``/`` is
  not part of a longer operator.  In practice we expose a flag
  ``treat_slash_slash_as_comment`` (default ``True``) that the dispatcher
  honours: when ``False`` the ``//`` operator is emitted unconditionally.
* Token positions use 1-based ``line`` and ``col`` fields.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto
from typing import Iterator, List, Optional


# ---------------------------------------------------------------------------
# Token types
# ---------------------------------------------------------------------------

class TokenType(Enum):
    KEYWORD     = auto()
    IDENTIFIER  = auto()
    INTEGER     = auto()
    FLOAT       = auto()
    STRING      = auto()
    OPERATOR    = auto()
    PUNCTUATION = auto()
    COMMENT     = auto()
    NEWLINE     = auto()
    WHITESPACE  = auto()
    UNKNOWN     = auto()


# ---------------------------------------------------------------------------
# Token dataclass
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Token:
    type:   TokenType
    value:  str
    line:   int   # 1-based
    col:    int   # 1-based

    def __repr__(self) -> str:
        return (
            f"Token({self.type.name}, {self.value!r}, "
            f"line={self.line}, col={self.col})"
        )


# ---------------------------------------------------------------------------
# Language definition – all sets / tables live here so they are easy to extend
# ---------------------------------------------------------------------------

# Reserved keywords (superset covering C / Java / Python-style languages)
KEYWORDS: frozenset[str] = frozenset({
    "if", "else", "elif", "while", "for", "do",
    "return", "break", "continue", "pass",
    "def", "class", "import", "from", "as",
    "in", "is", "not", "and", "or",
    "True", "False", "None",
    "int", "float", "bool", "str", "void",
    "new", "delete", "this", "self",
    "try", "except", "finally", "raise", "throw",
    "switch", "case", "default",
    "public", "private", "protected", "static",
    "const", "let", "var",
    "lambda", "yield", "async", "await",
    "with", "global", "nonlocal",
})

# Operators ordered longest-first so the scanner always picks the longest match.
# NOTE: "//" and "**" appear here as operators; whether "//" starts a comment
# is decided by the dispatcher *after* this list is consulted.
OPERATORS: tuple[str, ...] = (
    # 3-character
    "<<=", ">>=",
    # 2-character
    "==", "!=", "<=", ">=",
    "&&", "||", "**", "//",
    "<<", ">>",
    "+=", "-=", "*=", "/=", "%=", "&=", "|=", "^=",
    "->", "=>",
    "++", "--",
    # 1-character
    "+", "-", "*", "/", "%",
    "=", "<", ">",
    "!", "&", "|", "^", "~",
    ".",
)

# Single characters that are treated as punctuation
PUNCTUATION_CHARS: frozenset[str] = frozenset("(){}[];,:")


# ---------------------------------------------------------------------------
# Tokenizer
# ---------------------------------------------------------------------------

class Tokenizer:
    """
    Character-by-character tokenizer.

    Parameters
    ----------
    source:
        The raw source code string.
    include_whitespace:
        When *True* WHITESPACE tokens are emitted; otherwise they are skipped.
    include_comments:
        When *True* COMMENT tokens are emitted; otherwise they are skipped.
        Note: ``//`` and ``/* */`` are still *parsed* as comments regardless
        of this flag (they are consumed and not mis-identified as operators)
        unless ``treat_slash_slash_as_comment=False``.
    include_newlines:
        When *True* NEWLINE tokens are emitted; otherwise they are skipped.
    treat_slash_slash_as_comment:
        When *True* (the default) ``//`` starts a single-line comment.
        When *False* ``//`` is emitted as the floor-division/integer-division
        operator (useful for Python-style tokenisation where ``//`` has no
        comment meaning).
    """

    def __init__(
        self,
        source: str,
        *,
        include_whitespace:          bool = False,
        include_comments:            bool = False,
        include_newlines:            bool = False,
        treat_slash_slash_as_comment: bool = True,
    ) -> None:
        self._src  = source
        self._len  = len(source)
        self._pos  = 0
        self._line = 1
        self._col  = 1

        self._include_ws       = include_whitespace
        self._include_comments = include_comments
        self._include_newlines = include_newlines
        self._slash_slash_comment = treat_slash_slash_as_comment

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def tokenize(self) -> List[Token]:
        """Return the full list of tokens for the source string."""
        return list(self._token_iter())

    def __iter__(self) -> Iterator[Token]:
        return self._token_iter()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _token_iter(self) -> Iterator[Token]:
        """Lazily yield tokens one at a time."""
        # Reset state so the tokenizer can be iterated more than once
        self._pos  = 0
        self._line = 1
        self._col  = 1

        while self._pos < self._len:
            tok = self._next_token()
            if tok is None:
                continue

            if tok.type == TokenType.WHITESPACE and not self._include_ws:
                continue
            if tok.type == TokenType.COMMENT and not self._include_comments:
                continue
            if tok.type == TokenType.NEWLINE and not self._include_newlines:
                continue

            yield tok

    def _peek(self, offset: int = 0) -> Optional[str]:
        """Return the character at pos+offset, or None if out of range."""
        idx = self._pos + offset
        return self._src[idx] if idx < self._len else None

    def _advance(self) -> str:
        """Consume and return the current character, updating line/col."""
        ch = self._src[self._pos]
        self._pos += 1
        if ch == "\n":
            self._line += 1
            self._col = 1
        else:
            self._col += 1
        return ch

    def _advance_n(self, n: int) -> str:
        """Consume exactly *n* characters and return the combined string."""
        return "".join(self._advance() for _ in range(n))

    def _snapshot(self) -> tuple[int, int]:
        """Return (line, col) before consuming the next character."""
        return self._line, self._col

    # ------------------------------------------------------------------
    # Top-level dispatcher
    # ------------------------------------------------------------------

    def _next_token(self) -> Optional[Token]:
        ch = self._peek()
        if ch is None:
            return None

        # --- Newline ---
        if ch == "\n":
            line, col = self._snapshot()
            self._advance()
            return Token(TokenType.NEWLINE, "\n", line, col)

        # --- Whitespace (space / tab / carriage-return) ---
        if ch in " \t\r":
            return self._read_whitespace()

        # --- Comments (only when '//' or '/*' and the flag is set) ---
        if (
            ch == "/"
            and self._peek(1) in ("/", "*")
            and (self._peek(1) == "*" or self._slash_slash_comment)
        ):
            return self._read_comment()

        # --- String literals ---
        if ch in ('"', "'"):
            return self._read_string()

        # --- Numbers ---
        if ch.isdigit() or (
            ch == "." and self._peek(1) is not None and self._peek(1).isdigit()
        ):
            return self._read_number()

        # --- Identifiers / keywords ---
        if ch.isalpha() or ch == "_":
            return self._read_word()

        # --- Operators (longest-match) ---
        for op in OPERATORS:
            if self._src.startswith(op, self._pos):
                line, col = self._snapshot()
                self._advance_n(len(op))
                return Token(TokenType.OPERATOR, op, line, col)

        # --- Punctuation ---
        if ch in PUNCTUATION_CHARS:
            line, col = self._snapshot()
            self._advance()
            return Token(TokenType.PUNCTUATION, ch, line, col)

        # --- Unknown / unexpected character ---
        line, col = self._snapshot()
        self._advance()
        return Token(TokenType.UNKNOWN, ch, line, col)

    # ------------------------------------------------------------------
    # Specialised readers
    # ------------------------------------------------------------------

    def _read_whitespace(self) -> Token:
        line, col = self._snapshot()
        buf: list[str] = []
        while self._peek() in (" ", "\t", "\r"):
            buf.append(self._advance())
        return Token(TokenType.WHITESPACE, "".join(buf), line, col)

    def _read_word(self) -> Token:
        line, col = self._snapshot()
        buf: list[str] = []
        while (ch := self._peek()) is not None and (ch.isalnum() or ch == "_"):
            buf.append(self._advance())
        value = "".join(buf)
        ttype = TokenType.KEYWORD if value in KEYWORDS else TokenType.IDENTIFIER
        return Token(ttype, value, line, col)

    def _read_number(self) -> Token:
        """
        Consume an integer or floating-point literal.
        Supports decimal, 0x hex, 0o octal, 0b binary, and optional
        scientific notation (e/E) for floats.
        """
        line, col = self._snapshot()
        buf: list[str] = []
        is_float = False

        ch = self._peek()

        # Hex / octal / binary prefixes  (0x… / 0o… / 0b…)
        if ch == "0" and self._peek(1) in ("x", "X", "o", "O", "b", "B"):
            buf.append(self._advance())   # '0'
            buf.append(self._advance())   # prefix letter
            while (c := self._peek()) is not None and (c.isalnum() or c == "_"):
                buf.append(self._advance())
            return Token(TokenType.INTEGER, "".join(buf), line, col)

        # Regular decimal / float
        while (c := self._peek()) is not None and c.isdigit():
            buf.append(self._advance())

        # Fractional part – only consume '.' when not followed by another '.'
        if self._peek() == "." and (self._peek(1) is None or self._peek(1) != "."):
            is_float = True
            buf.append(self._advance())   # '.'
            while (c := self._peek()) is not None and c.isdigit():
                buf.append(self._advance())

        # Scientific notation
        if self._peek() in ("e", "E"):
            is_float = True
            buf.append(self._advance())   # 'e' or 'E'
            if self._peek() in ("+", "-"):
                buf.append(self._advance())
            while (c := self._peek()) is not None and c.isdigit():
                buf.append(self._advance())

        ttype = TokenType.FLOAT if is_float else TokenType.INTEGER
        return Token(ttype, "".join(buf), line, col)

    def _read_string(self) -> Token:
        """
        Consume a single- or double-quoted string literal.
        Handles escape sequences and unterminated strings gracefully.
        """
        line, col = self._snapshot()
        quote = self._advance()           # opening quote character
        buf: list[str] = [quote]

        while True:
            ch = self._peek()
            if ch is None or ch == "\n":
                # Unterminated string – return what we have
                break
            ch = self._advance()
            buf.append(ch)
            if ch == "\\" and self._peek() is not None:
                buf.append(self._advance())  # consume escaped character
                continue
            if ch == quote:
                break                        # closing quote found

        return Token(TokenType.STRING, "".join(buf), line, col)

    def _read_comment(self) -> Token:
        """
        Consume a ``//`` line comment or a ``/* … */`` block comment.
        """
        line, col = self._snapshot()
        buf: list[str] = []

        if self._peek(1) == "/":
            # Single-line comment: read until end of line (not consuming \\n)
            while (ch := self._peek()) is not None and ch != "\n":
                buf.append(self._advance())
        else:
            # Multi-line comment: read until '*/'
            buf.append(self._advance())  # '/'
            buf.append(self._advance())  # '*'
            while self._pos < self._len:
                if self._peek() == "*" and self._peek(1) == "/":
                    buf.append(self._advance())  # '*'
                    buf.append(self._advance())  # '/'
                    break
                buf.append(self._advance())

        return Token(TokenType.COMMENT, "".join(buf), line, col)


# ---------------------------------------------------------------------------
# Pretty-printer helper
# ---------------------------------------------------------------------------

def pretty_print(tokens: List[Token], *, show_position: bool = True) -> None:
    """Print a human-readable token table."""
    type_w  = max(len(t.type.name) for t in tokens) if tokens else 10
    value_w = min(max(len(repr(t.value)) for t in tokens) if tokens else 10, 40)

    header = f"{'TYPE':<{type_w}}  {'VALUE':<{value_w}}"
    if show_position:
        header += "  LINE  COL"
    print(header)
    print("-" * len(header))

    for t in tokens:
        value_repr = repr(t.value)
        if len(value_repr) > value_w:
            value_repr = value_repr[: value_w - 3] + "..."
        row = f"{t.type.name:<{type_w}}  {value_repr:<{value_w}}"
        if show_position:
            row += f"  {t.line:>4}  {t.col:>3}"
        print(row)
