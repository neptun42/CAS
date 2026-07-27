import pytest

from cas.utils.validators import (
    validate_amount,
    validate_string_length,
    validate_url,
    validate_user_id,
    validate_chat_id,
)


class TestValidateAmount:
    def test_float(self) -> None:
        assert validate_amount(5.25) == "5.25"

    def test_int(self) -> None:
        assert validate_amount(100) == "100"

    def test_string(self) -> None:
        assert validate_amount("10.50") == "10.50"

    def test_zero_raises(self) -> None:
        with pytest.raises(ValueError, match="positive"):
            validate_amount(0)

    def test_negative_raises(self) -> None:
        with pytest.raises(ValueError, match="positive"):
            validate_amount(-1)

    def test_huge_raises(self) -> None:
        with pytest.raises(ValueError, match="too large"):
            validate_amount(1e13)

    def test_invalid_string_raises(self) -> None:
        with pytest.raises(ValueError, match="Invalid amount"):
            validate_amount("not_a_number")


class TestValidateUrl:
    def test_valid_http(self) -> None:
        validate_url("http://example.com")

    def test_valid_https(self) -> None:
        validate_url("https://example.com")

    def test_require_https(self) -> None:
        with pytest.raises(ValueError, match="HTTPS"):
            validate_url("http://example.com", require_https=True)

    def test_empty_raises(self) -> None:
        with pytest.raises(ValueError, match="required"):
            validate_url("")

    def test_no_scheme_raises(self) -> None:
        with pytest.raises(ValueError, match="Invalid URL"):
            validate_url("example.com")


class TestValidateUserId:
    def test_valid(self) -> None:
        validate_user_id(12345)

    def test_zero_raises(self) -> None:
        with pytest.raises(ValueError):
            validate_user_id(0)

    def test_negative_raises(self) -> None:
        with pytest.raises(ValueError):
            validate_user_id(-1)


class TestValidateChatId:
    def test_valid_positive(self) -> None:
        validate_chat_id(12345)

    def test_valid_negative(self) -> None:
        validate_chat_id(-1001234567890)

    def test_zero_raises(self) -> None:
        with pytest.raises(ValueError):
            validate_chat_id(0)
