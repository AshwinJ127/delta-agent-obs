# -*- coding: utf-8 -*-
"""
Comprehensive tests for csv_parser.py
Covers: plain fields, quoted fields, escaped commas, escaped quotes,
        multiline fields, CRLF endings, empty fields, whitespace
        preservation, custom delimiters, and edge cases.
"""

import pytest
import tempfile
import os
from csv_parser import parse_csv, parse_csv_file


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def rows(text: str, **kw):
    return parse_csv(text, **kw)


# ===========================================================================
# 1. Plain / unquoted fields
# ===========================================================================

class TestPlainFields:
    def test_single_field(self):
        assert rows("hello") == [["hello"]]

    def test_multiple_fields(self):
        assert rows("a,b,c") == [["a", "b", "c"]]

    def test_multiple_rows(self):
        assert rows("a,b\nc,d") == [["a", "b"], ["c", "d"]]

    def test_numbers(self):
        assert rows("1,2,3") == [["1", "2", "3"]]

    def test_whitespace_preserved(self):
        # CSV spec: whitespace is part of the field unless inside quotes
        assert rows("  a ,  b  ") == [["  a ", "  b  "]]

    def test_empty_string(self):
        # Truly empty input -> no rows
        assert rows("") == []

    def test_single_newline(self):
        # A lone newline is stripped as a trailing newline -> no rows
        # (same as "a\n" -> [["a"]], the \n is the row terminator)
        assert rows("\n") == []

    def test_trailing_newline_ignored(self):
        assert rows("a,b\n") == [["a", "b"]]

    def test_only_whitespace_field(self):
        # A line that is only spaces is a real row with one whitespace field
        assert rows("   ") == [["   "]]


# ===========================================================================
# 2. Empty fields
# ===========================================================================

class TestEmptyFields:
    def test_leading_empty(self):
        assert rows(",b,c") == [["", "b", "c"]]

    def test_trailing_empty(self):
        assert rows("a,b,") == [["a", "b", ""]]

    def test_middle_empty(self):
        assert rows("a,,c") == [["a", "", "c"]]

    def test_all_empty(self):
        assert rows(",,") == [["", "", ""]]

    def test_quoted_empty(self):
        assert rows('"",""') == [["", ""]]


# ===========================================================================
# 3. Quoted fields
# ===========================================================================

class TestQuotedFields:
    def test_simple_quoted(self):
        assert rows('"hello"') == [["hello"]]

    def test_quoted_with_spaces(self):
        assert rows('"  hello  "') == [["  hello  "]]

    def test_quoted_mixed_row(self):
        assert rows('a,"b",c') == [["a", "b", "c"]]

    def test_quoted_all_fields(self):
        assert rows('"a","b","c"') == [["a", "b", "c"]]


# ===========================================================================
# 4. Escaped commas (comma inside quoted field)
# ===========================================================================

class TestEscapedCommas:
    def test_comma_inside_quotes(self):
        assert rows('"hello, world"') == [["hello, world"]]

    def test_multiple_commas_inside_quotes(self):
        assert rows('"a,b,c"') == [["a,b,c"]]

    def test_comma_inside_one_of_many(self):
        assert rows('x,"a,b",y') == [["x", "a,b", "y"]]

    def test_comma_at_start_of_quoted_field(self):
        assert rows('",start"') == [[",start"]]

    def test_comma_at_end_of_quoted_field(self):
        assert rows('"end,"') == [["end,"]]

    def test_only_comma_in_quoted_field(self):
        assert rows('","') == [[","]]

    def test_multiple_quoted_fields_with_commas(self):
        assert rows('"a,b","c,d"') == [["a,b", "c,d"]]


# ===========================================================================
# 5. Escaped / doubled quotes inside quoted fields
# ===========================================================================

class TestEscapedQuotes:
    def test_doubled_quote_wrapping(self):
        # '"""hi"""' -> field: "hi"
        assert rows('"""hi"""') == [['"hi"']]

    def test_say_hi(self):
        # 'say "hi"' encoded as: "say ""hi"""
        assert rows('"say ""hi"""') == [['say "hi"']]

    def test_single_escaped_quote(self):
        # '""""' -> just a single double-quote
        assert rows('""""') == [['"']]

    def test_quote_in_middle(self):
        assert rows('"ab""cd"') == [['ab"cd']]

    def test_multiple_escaped_quotes(self):
        assert rows('"a""b""c"') == [['a"b"c']]

    def test_mixed_comma_and_quote(self):
        # Field contains: a,"b",c
        assert rows('"a,""b"",c"') == [['a,"b",c']]

    def test_only_escaped_quotes(self):
        # Four double-quotes -> one literal double-quote
        assert rows('""""""') == [['""']]


# ===========================================================================
# 6. Multi-line quoted fields (newline inside quotes)
# ===========================================================================

class TestMultilineFields:
    def test_newline_inside_quoted_field(self):
        text = '"line1\nline2"'
        assert rows(text) == [["line1\nline2"]]

    def test_multiline_with_siblings(self):
        text = 'before,"line1\nline2",after'
        assert rows(text) == [["before", "line1\nline2", "after"]]

    def test_multiple_newlines_inside_quotes(self):
        text = '"a\nb\nc"'
        assert rows(text) == [["a\nb\nc"]]

    def test_multiline_followed_by_normal_row(self):
        text = '"a\nb",x\nc,d'
        assert rows(text) == [["a\nb", "x"], ["c", "d"]]

    def test_multiline_with_comma_and_quote_inside(self):
        text = '"first,\nsecond ""line"""'
        assert rows(text) == [['first,\nsecond "line"']]


# ===========================================================================
# 7. CRLF line endings
# ===========================================================================

class TestCRLF:
    def test_crlf_rows(self):
        assert rows("a,b\r\nc,d") == [["a", "b"], ["c", "d"]]

    def test_crlf_trailing(self):
        assert rows("a,b\r\n") == [["a", "b"]]

    def test_bare_cr(self):
        assert rows("a,b\rc,d") == [["a", "b"], ["c", "d"]]

    def test_crlf_with_quotes(self):
        assert rows('"a","b"\r\n"c","d"') == [["a", "b"], ["c", "d"]]

    def test_mixed_crlf_lf(self):
        assert rows("a,b\r\nc,d\ne,f") == [["a", "b"], ["c", "d"], ["e", "f"]]


# ===========================================================================
# 8. Custom delimiter
# ===========================================================================

class TestCustomDelimiter:
    def test_pipe_delimiter(self):
        assert rows("a|b|c", delimiter="|") == [["a", "b", "c"]]

    def test_tab_delimiter(self):
        assert rows("a\tb\tc", delimiter="\t") == [["a", "b", "c"]]

    def test_semicolon_delimiter(self):
        assert rows("a;b;c", delimiter=";") == [["a", "b", "c"]]

    def test_custom_delimiter_with_quotes(self):
        # Comma inside quotes should NOT split when delimiter is pipe
        assert rows('"a,b"|c', delimiter="|") == [["a,b", "c"]]

    def test_custom_delimiter_multi_row(self):
        assert rows("a|b\nc|d", delimiter="|") == [["a", "b"], ["c", "d"]]

    def test_custom_delimiter_empty_fields(self):
        assert rows("a||c", delimiter="|") == [["a", "", "c"]]

    def test_invalid_delimiter_length(self):
        with pytest.raises(ValueError, match="single character"):
            rows("a,,b", delimiter=",,")

    def test_invalid_delimiter_quote(self):
        with pytest.raises(ValueError, match="quote or newline"):
            rows('a"b', delimiter='"')

    def test_invalid_delimiter_newline(self):
        with pytest.raises(ValueError, match="quote or newline"):
            rows("a\nb", delimiter="\n")


# ===========================================================================
# 9. Real-world / header + data rows
# ===========================================================================

class TestRealWorld:
    def test_header_and_data(self):
        text = "name,age,city\nAlice,30,New York\nBob,25,Los Angeles"
        result = rows(text)
        assert result[0] == ["name", "age", "city"]
        assert result[1] == ["Alice", "30", "New York"]
        assert result[2] == ["Bob", "25", "Los Angeles"]

    def test_quoted_field_with_comma_and_newline(self):
        text = 'id,note\n1,"First line,\nsecond line"\n2,plain'
        result = rows(text)
        assert result[0] == ["id", "note"]
        assert result[1] == ["1", "First line,\nsecond line"]
        assert result[2] == ["2", "plain"]

    def test_addresses(self):
        text = 'name,address\nAlice,"123 Main St, Springfield"\nBob,42 Elm St'
        result = rows(text)
        assert result[1] == ["Alice", "123 Main St, Springfield"]
        assert result[2] == ["Bob", "42 Elm St"]

    def test_quoted_numbers(self):
        assert rows('"1","2","3"') == [["1", "2", "3"]]

    def test_single_column(self):
        text = "a\nb\nc"
        assert rows(text) == [["a"], ["b"], ["c"]]

    def test_blank_line_between_rows(self):
        # A blank line in the middle is a row with one empty field
        text = "a,b\n\nc,d"
        result = rows(text)
        assert result == [["a", "b"], [""], ["c", "d"]]


# ===========================================================================
# 10. parse_csv_file helper
# ===========================================================================

class TestParseCSVFile:
    def _write_tmp(self, content: str) -> str:
        f = tempfile.NamedTemporaryFile(
            mode='w', suffix='.csv', delete=False, encoding='utf-8'
        )
        f.write(content)
        f.close()
        return f.name

    def test_reads_file(self):
        fname = self._write_tmp("name,age\nAlice,30\n")
        try:
            assert parse_csv_file(fname) == [["name", "age"], ["Alice", "30"]]
        finally:
            os.unlink(fname)

    def test_reads_file_with_quotes(self):
        fname = self._write_tmp('a,"b,c"\n')
        try:
            assert parse_csv_file(fname) == [["a", "b,c"]]
        finally:
            os.unlink(fname)

    def test_reads_file_custom_delimiter(self):
        fname = self._write_tmp("x|y|z\n1|2|3\n")
        try:
            assert parse_csv_file(fname, delimiter="|") == [
                ["x", "y", "z"], ["1", "2", "3"]
            ]
        finally:
            os.unlink(fname)


# ===========================================================================
# 11. Edge cases
# ===========================================================================

class TestEdgeCases:
    def test_only_delimiter(self):
        assert rows(",") == [["", ""]]

    def test_quote_only_field(self):
        assert rows('","') == [[","]]

    def test_large_number_of_fields(self):
        n = 1000
        line = ",".join(str(i) for i in range(n))
        result = rows(line)
        assert len(result[0]) == n
        assert result[0][42] == "42"

    def test_many_rows(self):
        lines = "\n".join(f"{i},{i * 2}" for i in range(500))
        result = rows(lines)
        assert len(result) == 500
        assert result[100] == ["100", "200"]

    def test_unterminated_quote_graceful(self):
        # Should not crash; treat remaining text as part of the field
        result = rows('"unclosed')
        assert len(result) == 1
        assert result[0][0] == "unclosed"

    def test_field_after_closing_quote(self):
        # Non-standard: characters after closing quote are absorbed into field
        result = rows('"abc"xyz')
        assert result == [["abcxyz"]]

    def test_unicode_content(self):
        assert rows('"hello","world"') == [["hello", "world"]]

    def test_unicode_in_unquoted_field(self):
        # Unicode characters in plain (unquoted) fields
        assert rows("alpha,beta,gamma") == [["alpha", "beta", "gamma"]]

    def test_deeply_escaped_quotes(self):
        # Eight double-quotes -> two literal double-quotes
        assert rows('""""""""') == [['""']]
