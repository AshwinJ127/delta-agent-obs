# -*- coding: utf-8 -*-
# CSV parser -- no csv module used.
#
# Handles:
#   - Quoted fields   : "hello, world" -> single field containing a comma
#   - Escaped quotes  : doubled double-quotes inside quoted fields ("") -> "
#   - Newlines inside quoted fields
#   - Unquoted fields with leading/trailing whitespace preserved
#   - CRLF and LF line endings

from typing import List


# ---------------------------------------------------------------------------
# Core token-level parser
# ---------------------------------------------------------------------------

def _parse_row(line_iter, first_line: str, delimiter: str = ','):
    """
    Parse a single CSV row from *first_line*, consuming additional lines from
    *line_iter* only when an open quoted field spans multiple lines.

    Returns a list of field strings for the row.
    """
    fields: List[str] = []
    field_chars: List[str] = []
    in_quotes = False
    i = 0
    text = first_line  # current working buffer

    while True:
        while i < len(text):
            ch = text[i]

            if in_quotes:
                if ch == '"':
                    # Peek at the next character
                    if i + 1 < len(text) and text[i + 1] == '"':
                        # Escaped double-quote inside a quoted field -> literal "
                        field_chars.append('"')
                        i += 2
                    else:
                        # Closing quote
                        in_quotes = False
                        i += 1
                else:
                    field_chars.append(ch)
                    i += 1

            else:  # not in quotes
                if ch == '"':
                    # Opening quote
                    in_quotes = True
                    i += 1
                elif ch == delimiter:
                    # Field separator
                    fields.append(''.join(field_chars))
                    field_chars = []
                    i += 1
                else:
                    field_chars.append(ch)
                    i += 1

        # Exhausted current text buffer
        if in_quotes:
            # The quoted field continues on the next source line
            try:
                next_line = next(line_iter)
            except StopIteration:
                # Unterminated quoted field - treat remaining as-is
                break
            # Preserve the newline that ended the previous buffer
            field_chars.append('\n')
            text = next_line
            i = 0
        else:
            # Row is complete
            break

    fields.append(''.join(field_chars))
    return fields


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_csv(text: str, delimiter: str = ',') -> List[List[str]]:
    """
    Parse *text* as CSV and return a list of rows, each row being a list of
    field strings.

    Supports:
      * Quoted fields (double-quote character)
      * Escaped double-quotes inside quoted fields (doubled)
      * Commas (or custom delimiter) inside quoted fields
      * Newlines inside quoted fields
      * CRLF and LF line endings

    Args:
        text:      Raw CSV text to parse.
        delimiter: Field separator character (default ',').

    Returns:
        List of rows; each row is a list of field strings.

    Raises:
        ValueError: If *delimiter* is not a single non-quote, non-newline char.
    """
    if len(delimiter) != 1:
        raise ValueError("delimiter must be a single character")
    if delimiter in ('"', '\n', '\r'):
        raise ValueError("delimiter cannot be a quote or newline character")

    # Normalise line endings -> LF only
    text = text.replace('\r\n', '\n').replace('\r', '\n')

    # Split into raw lines (we may need to re-join for multi-line quoted fields)
    raw_lines = text.split('\n')

    # Remove a single trailing empty string produced by a terminal newline
    if raw_lines and raw_lines[-1] == '':
        raw_lines = raw_lines[:-1]

    rows: List[List[str]] = []
    line_iter = iter(raw_lines)

    for line in line_iter:
        row = _parse_row(line_iter, line, delimiter=delimiter)
        rows.append(row)

    return rows


def parse_csv_file(filepath: str, delimiter: str = ',') -> List[List[str]]:
    """
    Convenience wrapper: read *filepath* and return parsed rows.

    Args:
        filepath:  Path to the CSV file.
        delimiter: Field separator character (default ',').

    Returns:
        List of rows; each row is a list of field strings.
    """
    with open(filepath, 'r', encoding='utf-8', newline='') as fh:
        return parse_csv(fh.read(), delimiter=delimiter)
