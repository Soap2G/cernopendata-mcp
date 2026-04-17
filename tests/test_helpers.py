"""Tests for the shared tool helpers."""

from __future__ import annotations

import pytest

from cernopendata_mcp.tools._helpers import (
    coerce_recid,
    format_error,
    require_one_identifier,
)


class TestCoerceRecid:
    def test_none(self) -> None:
        assert coerce_recid(None) is None

    def test_int_passthrough(self) -> None:
        assert coerce_recid(12345) == 12345

    def test_string_parsed(self) -> None:
        assert coerce_recid("12345") == 12345

    def test_stripped(self) -> None:
        assert coerce_recid("  12345  ") == 12345

    def test_invalid_raises(self) -> None:
        with pytest.raises(ValueError, match="recid must be an integer"):
            coerce_recid("abc")


class TestRequireOneIdentifier:
    def test_one_ok(self) -> None:
        assert require_one_identifier(recid=1, doi=None, title=None) is None
        assert require_one_identifier(recid=None, doi="x", title=None) is None
        assert require_one_identifier(recid=None, doi=None, title="x") is None

    def test_none_returns_error(self) -> None:
        result = require_one_identifier(None, None, None)
        assert result is not None
        assert "No identifier provided" in result
        assert "Recovery steps" in result

    def test_multiple_returns_error(self) -> None:
        result = require_one_identifier(1, "x", None)
        assert result is not None
        assert "Multiple identifiers provided" in result


class TestFormatError:
    def test_basic(self) -> None:
        s = format_error(ValueError("nope"))
        assert s == "Error: nope"

    def test_with_recovery(self) -> None:
        s = format_error(
            ValueError("nope"),
            recovery=["step 1", "step 2"],
        )
        assert "Error: nope" in s
        assert "Recovery steps:" in s
        assert "- step 1" in s
        assert "- step 2" in s
