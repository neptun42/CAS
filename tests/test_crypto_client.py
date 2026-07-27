import pytest

from cas.crypto.client import CryptoPayClient, _validate_amount, _validate_str_len
from cas.crypto.exceptions import CryptoPayValidationError, CryptoPayAPIError
from cas.crypto.models import CryptoAsset, PaidButtonName


class TestValidation:
    def test_validate_amount_float(self) -> None:
        assert _validate_amount(5.25) == "5.25"

    def test_validate_amount_int(self) -> None:
        assert _validate_amount(100) == "100"

    def test_validate_amount_string(self) -> None:
        assert _validate_amount("125.50") == "125.50"

    def test_validate_amount_zero(self) -> None:
        with pytest.raises(CryptoPayValidationError):
            _validate_amount(0)

    def test_validate_amount_negative(self) -> None:
        with pytest.raises(CryptoPayValidationError):
            _validate_amount(-1)

    def test_validate_str_len_ok(self) -> None:
        _validate_str_len("short", 100, "field")

    def test_validate_str_len_too_long(self) -> None:
        with pytest.raises(CryptoPayValidationError):
            _validate_str_len("x" * 200, 100, "field")

    def test_validate_str_len_none(self) -> None:
        _validate_str_len(None, 100, "field")


class TestCryptoPayClientInit:
    def test_empty_token_raises(self) -> None:
        with pytest.raises(CryptoPayValidationError):
            CryptoPayClient("")

    def test_none_token_raises(self) -> None:
        with pytest.raises(CryptoPayValidationError):
            CryptoPayClient(None)  # type: ignore

    def test_testnet_url(self) -> None:
        client = CryptoPayClient("token", testnet=True)
        assert "testnet" in client._base_url

    def test_mainnet_url(self) -> None:
        client = CryptoPayClient("token", testnet=False)
        assert "testnet" not in client._base_url

    def test_custom_base_url(self) -> None:
        client = CryptoPayClient("token", base_url="https://custom.example.com")
        assert client._base_url == "https://custom.example.com"


class TestCreateInvoiceValidation:
    async def test_crypto_requires_asset(self) -> None:
        client = CryptoPayClient("token")
        with pytest.raises(CryptoPayValidationError, match="asset is required"):
            await client.create_invoice(amount=1.0, currency_type="crypto")

    async def test_fiat_requires_fiat(self) -> None:
        client = CryptoPayClient("token")
        with pytest.raises(CryptoPayValidationError, match="fiat is required"):
            await client.create_invoice(amount=1.0, currency_type="fiat")

    async def test_paid_btn_requires_url(self) -> None:
        client = CryptoPayClient("token")
        with pytest.raises(CryptoPayValidationError, match="paid_btn_url is required"):
            await client.create_invoice(
                amount=1.0,
                asset=CryptoAsset.USDT,
                paid_btn_name=PaidButtonName.VIEW_ITEM,
            )

    async def test_paid_btn_url_must_be_http(self) -> None:
        client = CryptoPayClient("token")
        with pytest.raises(CryptoPayValidationError, match="paid_btn_url must start"):
            await client.create_invoice(
                amount=1.0,
                asset=CryptoAsset.USDT,
                paid_btn_name=PaidButtonName.VIEW_ITEM,
                paid_btn_url="ftp://bad.url",
            )

    async def test_expires_in_range(self) -> None:
        client = CryptoPayClient("token")
        with pytest.raises(CryptoPayValidationError, match="expires_in"):
            await client.create_invoice(amount=1.0, asset=CryptoAsset.USDT, expires_in=0)
        with pytest.raises(CryptoPayValidationError, match="expires_in"):
            await client.create_invoice(amount=1.0, asset=CryptoAsset.USDT, expires_in=9999999)


class TestTransferValidation:
    async def test_invalid_user_id(self) -> None:
        client = CryptoPayClient("token")
        with pytest.raises(CryptoPayValidationError, match="user_id"):
            await client.transfer(
                user_id=0, asset=CryptoAsset.USDT, amount=1.0, spend_id="abc"
            )

    async def test_empty_spend_id(self) -> None:
        client = CryptoPayClient("token")
        with pytest.raises(CryptoPayValidationError, match="spend_id is required"):
            await client.transfer(
                user_id=123, asset=CryptoAsset.USDT, amount=1.0, spend_id=""
            )


class TestPaginationValidation:
    async def test_invalid_count(self) -> None:
        client = CryptoPayClient("token")
        with pytest.raises(CryptoPayValidationError, match="count"):
            await client.get_invoices(count=0)
        with pytest.raises(CryptoPayValidationError, match="count"):
            await client.get_invoices(count=1001)

    async def test_negative_offset(self) -> None:
        client = CryptoPayClient("token")
        with pytest.raises(CryptoPayValidationError, match="offset"):
            await client.get_invoices(offset=-1)
