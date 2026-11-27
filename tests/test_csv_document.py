"""Tests for the pure CSV document model (openspec change csv-data-integrity)."""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from conftest import REPO_ROOT
from vg_notebook.editors.csv_document import (
    DELIMITER_CANDIDATES,
    CsvDocument,
    detect_delimiter,
    detect_newline,
    has_trailing_newline,
    parse,
    serialize,
)

# --------------------------------------------------------------------- parse


class TestParse:
    def test_quoted_delimiter(self):
        assert parse('id,nombre\n1,"Pérez, Ana"\n', ",") == [["id", "nombre"], ["1", "Pérez, Ana"]]

    def test_doubled_quotes(self):
        assert parse('a\n"dijo ""hola"""\n', ",") == [["a"], ['dijo "hola"']]

    def test_multiline_field(self):
        assert parse('a,b\n1,"línea 1\nlínea 2"\n', ",") == [["a", "b"], ["1", "línea 1\nlínea 2"]]

    def test_multiline_field_with_crlf(self):
        assert parse('a,b\r\n1,"x\r\ny"\r\n', ",") == [["a", "b"], ["1", "x\r\ny"]]

    def test_ragged_rows_keep_their_length(self):
        assert parse("a,b,c\n1\n4,5,6\n", ",") == [["a", "b", "c"], ["1"], ["4", "5", "6"]]

    def test_blank_lines_are_empty_rows(self):
        assert parse("a\n\nb\n", ",") == [["a"], [], ["b"]]

    def test_empty_text(self):
        assert parse("", ",") == []

    def test_unclosed_quote_is_lenient(self):
        assert parse('a,"b', ",") == [["a", "b"]]

    def test_semicolon(self):
        assert parse("x;y\n4;5", ";") == [["x", "y"], ["4", "5"]]


# ----------------------------------------------------------------- serialize


class TestSerialize:
    def test_quotes_only_when_needed(self):
        rows = [["id", "nombre"], ["2", "Pérez, Ana"], ["3", 'dijo "hola"']]
        assert serialize(rows, ",") == 'id,nombre\n2,"Pérez, Ana"\n3,"dijo ""hola"""\n'

    def test_newline_and_no_trailing_newline(self):
        assert (
            serialize([["a", "b"], ["1", "2"]], ",", "\r\n", trailing_newline=False) == "a,b\r\n1,2"
        )

    def test_ragged_rows(self):
        assert serialize([["a", "b", "c"], ["1"], ["4", "5", "7"]], ",") == "a,b,c\n1\n4,5,7\n"

    def test_single_empty_cell_is_distinguished_from_empty_row(self):
        text = serialize([[""], []], ",")
        assert parse(text, ",") == [[""], []]


cell = st.text(
    alphabet=st.one_of(
        st.sampled_from([",", ";", "\t", "|", '"', "\r", "\n", " ", "a", "ñ", "€"]),
        st.characters(blacklist_categories=("Cs",)),
    ),
    max_size=8,
)
row = st.lists(cell, max_size=5)


@settings(max_examples=300, deadline=None)
@given(
    rows=st.lists(row, max_size=6),
    delimiter=st.sampled_from(DELIMITER_CANDIDATES),
    newline=st.sampled_from(["\n", "\r\n", "\r"]),
)
def test_roundtrip_with_trailing_newline(rows, delimiter, newline):
    assert parse(serialize(rows, delimiter, newline, True), delimiter) == rows


@settings(max_examples=300, deadline=None)
@given(
    rows=st.lists(row, max_size=6),
    delimiter=st.sampled_from(DELIMITER_CANDIDATES),
    newline=st.sampled_from(["\n", "\r\n", "\r"]),
)
def test_roundtrip_without_trailing_newline(rows, delimiter, newline):
    # Without a final line break a trailing empty row cannot be represented
    # (see design D2), so the property is stated without trailing empty rows.
    while rows and rows[-1] == []:
        rows.pop()
    assert parse(serialize(rows, delimiter, newline, False), delimiter) == rows


# ------------------------------------------------------------------ newlines


class TestNewline:
    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("a\nb\n", "\n"),
            ("a\r\nb\r\n", "\r\n"),
            ("a\rb\r", "\r"),
            ("a\r\nb\r\nc\rd", "\r\n"),  # majority wins
            ("a\r\nb\n", "\n"),  # tie
            ("abc", "\n"),  # no line breaks
            ('a,"x\r\ny"\nb\n', "\n"),  # breaks inside quotes do not count
        ],
    )
    def test_detect_newline(self, text, expected):
        assert detect_newline(text) == expected

    def test_trailing_newline(self):
        assert has_trailing_newline("a\n")
        assert has_trailing_newline("a\r")
        assert not has_trailing_newline("a")
        assert has_trailing_newline("")


# ---------------------------------------------------------------- delimiters


class TestDetectDelimiter:
    def test_semicolon_with_comma_default(self):
        assert detect_delimiter("a;b\n1;2\n", ",") == ";"

    def test_single_column_uses_default(self):
        assert detect_delimiter("nombre\nAna\n", ";") == ";"

    def test_empty_uses_default(self):
        assert detect_delimiter("", "|") == "|"

    def test_tsv_suffix_always_tab(self):
        assert detect_delimiter("a,b\tc\n1,2\t3\n", ",", suffix=".tsv") == "\t"
        assert detect_delimiter("a,b\n", ",", suffix=".TSV") == "\t"

    def test_pipe_and_tab(self):
        assert detect_delimiter("x|y\n1|2\n", ",") == "|"
        assert detect_delimiter("x\ty\n1\t2\n", ",") == "\t"

    def test_ragged_rows_resolved_by_header_count(self):
        assert detect_delimiter("a,b\n1,2,3\n", ";") == ","
        assert detect_delimiter("a;b;c\n1\n4;5;6\n", ",") == ";"

    def test_quoted_delimiters_in_header_do_not_count(self):
        assert detect_delimiter('"a;b",c\n1,2,3\n', ";") == ","

    def test_tie_prefers_default_when_tied(self):
        assert detect_delimiter("a,b;c\n1\n", ";") == ";"

    def test_tie_without_default_uses_candidate_order(self):
        assert detect_delimiter("a;b|c\n1\n", ",") == ";"

    @pytest.mark.parametrize("name", ["endpoints.csv", "test.csv"])
    def test_sample_files(self, name):
        with (REPO_ROOT / "sample-files" / name).open(encoding="utf-8", newline="") as handle:
            text = handle.read()
        assert detect_delimiter(text, ",") == ";"


# ------------------------------------------------------------------ document


class TestCsvDocument:
    @pytest.mark.parametrize(
        "text",
        [
            '"a","b"\r\n"1","2"\r\n',  # unnecessary quotes + CRLF
            "a,b\n1,2",  # no trailing newline
            "a;b\r\n1;2\r3;4\r\n",  # mixed line endings
            "",
            "a,b,c\n1\n4,5,6\n",
        ],
    )
    def test_open_without_changes_is_clean_and_identical(self, text):
        doc = CsvDocument.from_text(text, default_delimiter=",")
        assert not doc.is_dirty
        doc.set_rows(doc.rows)
        assert doc.text == text
        assert not doc.is_dirty

    def test_edit_and_restore_returns_saved_bytes(self):
        text = '"a","b"\r\n"1","2"\r\n'
        doc = CsvDocument.from_text(text, default_delimiter=",")
        doc.set_cell(1, 0, "9")
        assert doc.is_dirty
        assert doc.text == "a,b\r\n9,2\r\n"
        doc.set_cell(1, 0, "1")
        assert doc.text == text
        assert not doc.is_dirty

    def test_edit_keeps_newline_and_missing_trailing_newline(self):
        doc = CsvDocument.from_text("a,b\r\n1,2", default_delimiter=",")
        doc.set_cell(1, 1, "x")
        assert doc.text == "a,b\r\n1,x"

    def test_set_text_keeps_malformed_text_verbatim(self):
        doc = CsvDocument.from_text("", default_delimiter=",")
        doc.set_text('a,"b')
        assert doc.text == 'a,"b'
        assert doc.rows == [["a", "b"]]

    def test_short_row_kept_when_editing_another(self):
        doc = CsvDocument.from_text("a,b,c\n1\n4,5,6\n", default_delimiter=",")
        doc.set_cell(2, 2, "7")
        assert doc.text == "a,b,c\n1\n4,5,7\n"

    def test_set_cell_extends_row(self):
        doc = CsvDocument.from_text("a,b,c\n1\n4,5,6\n", default_delimiter=",")
        doc.set_cell(1, 2, "x")
        assert doc.text == "a,b,c\n1,,x\n4,5,6\n"

    def test_set_empty_value_in_missing_cell_is_noop(self):
        doc = CsvDocument.from_text("a,b,c\n1\n", default_delimiter=",")
        doc.set_cell(1, 2, "")
        assert not doc.is_dirty

    def test_width_header_and_data(self):
        doc = CsvDocument.from_text("a,b\n1,2,3\n", default_delimiter=",")
        assert doc.width == 3
        assert doc.header == ["a", "b"]
        assert doc.data_rows == [["1", "2", "3"]]

    def test_insert_first_row_in_header_only_file(self):
        doc = CsvDocument.from_text("a,b,c", default_delimiter=",")
        doc.insert_row(1)
        doc.set_cell(1, 0, "1")
        assert doc.text == "a,b,c\n1,,"

    def test_delete_row(self):
        doc = CsvDocument.from_text("a\n1\n2\n", default_delimiter=",")
        doc.delete_row(1)
        assert doc.text == "a\n2\n"

    def test_mark_saved(self):
        doc = CsvDocument.from_text("a\n1\n", default_delimiter=",")
        doc.set_cell(1, 0, "2")
        doc.mark_saved()
        assert not doc.is_dirty
        assert doc.saved_text == "a\n2\n"

    def test_from_rows_is_saved(self):
        doc = CsvDocument.from_rows([["a", "b"], ["1", "x,y"]], delimiter=",")
        assert doc.text == 'a,b\n1,"x,y"\n'
        assert not doc.is_dirty

    def test_rows_returns_a_copy(self):
        doc = CsvDocument.from_text("a\n1\n", default_delimiter=",")
        doc.rows[0][0] = "zzz"
        assert doc.header == ["a"]
