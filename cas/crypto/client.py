from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional, Union

import ssl
import aiohttp

from cas.crypto.exceptions import CryptoPayAPIError, CryptoPayValidationError
from cas.crypto.models import (
    Application,
    AppStats,
    Balance,
    Check,
    CryptoAsset,
    Currency,
    ExchangeRate,
    FiatCurrency,
    Invoice,
    InvoiceStatus,
    PaidButtonName,
    Transfer,
)

logger = logging.getLogger("cas.crypto")

_MAINNET_URL = "https://pay.crypt.bot"
_TESTNET_URL = "https://testnet-pay.crypt.bot"

_MAX_DESCRIPTION_LEN = 1024
_MAX_HIDDEN_MESSAGE_LEN = 2048
_MAX_PAYLOAD_LEN = 4096
_MAX_COMMENT_LEN = 1024
_MAX_SPEND_ID_LEN = 64
_MAX_EXPIRES_IN = 2678400
_MIN_EXPIRES_IN = 1
_MAX_COUNT = 1000
_MIN_COUNT = 1


def _validate_amount(amount: Union[str, float, int]) -> str:
    if isinstance(amount, (int, float)):
        if amount <= 0:
            raise CryptoPayValidationError("amount must be positive")
        return str(amount)
    if not amount or float(amount) <= 0:
        raise CryptoPayValidationError("amount must be a positive number")
    return amount


def _validate_str_len(value: Optional[str], max_len: int, field: str) -> None:
    if value is not None and len(value) > max_len:
        raise CryptoPayValidationError(f"{field} exceeds maximum length of {max_len}")


class CryptoPayClient:
    """Async client for the Crypto Pay API (Crypto Bot / @CryptoBot)."""

    def __init__(
        self,
        api_token: str,
        *,
        testnet: bool = False,
        base_url: Optional[str] = None,
        timeout: float = 30.0,
        session: Optional[aiohttp.ClientSession] = None,
    ) -> None:
        if not api_token or not isinstance(api_token, str):
            raise CryptoPayValidationError("api_token is required and must be a non-empty string")
        self._token = api_token
        self._base_url = base_url or (_TESTNET_URL if testnet else _MAINNET_URL)
        self._timeout = aiohttp.ClientTimeout(total=timeout)
        self._session = session
        self._owns_session = session is None

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            ssl_ctx = ssl.create_default_context()
            connector = aiohttp.TCPConnector(ssl=ssl_ctx, limit_per_host=10)
            self._session = aiohttp.ClientSession(
                timeout=self._timeout,
                connector=connector,
                headers={
                    "Crypto-Pay-Token": self._token,
                    "Content-Type": "application/json",
                },
            )
            self._owns_session = True
        return self._session

    async def _request(self, method: str, params: Optional[dict[str, Any]] = None) -> Any:
        url = f"{self._base_url}/api/{method}"
        session = await self._get_session()
        try:
            async with session.post(url, json=params) as resp:
                data = await resp.json()
        except aiohttp.ClientError as exc:
            raise CryptoPayAPIError(-1, "NetworkError", str(exc)) from exc

        if not data.get("ok"):
            err = data.get("error", {})
            raise CryptoPayAPIError(
                code=err.get("code", -1),
                name=err.get("name", "UnknownError"),
                message=err.get("message", ""),
            )
        return data.get("result")

    async def close(self) -> None:
        if self._session and not self._session.closed and self._owns_session:
            await self._session.close()

    async def __aenter__(self) -> CryptoPayClient:
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.close()

    # ── API Methods ──────────────────────────────────────────

    async def get_me(self) -> Application:
        result = await self._request("getMe")
        return Application.model_validate(result)

    async def create_invoice(
        self,
        amount: Union[str, float, int],
        *,
        currency_type: str = "crypto",
        asset: Optional[Union[CryptoAsset, str]] = None,
        fiat: Optional[Union[FiatCurrency, str]] = None,
        accepted_assets: Optional[list[Union[CryptoAsset, str]]] = None,
        swap_to: Optional[Union[CryptoAsset, str]] = None,
        description: Optional[str] = None,
        hidden_message: Optional[str] = None,
        paid_btn_name: Optional[Union[PaidButtonName, str]] = None,
        paid_btn_url: Optional[str] = None,
        payload: Optional[str] = None,
        allow_comments: bool = True,
        allow_anonymous: bool = True,
        expires_in: Optional[int] = None,
    ) -> Invoice:
        amount_str = _validate_amount(amount)
        _validate_str_len(description, _MAX_DESCRIPTION_LEN, "description")
        _validate_str_len(hidden_message, _MAX_HIDDEN_MESSAGE_LEN, "hidden_message")
        _validate_str_len(payload, _MAX_PAYLOAD_LEN, "payload")

        if currency_type == "crypto" and not asset:
            raise CryptoPayValidationError("asset is required when currency_type is 'crypto'")
        if currency_type == "fiat" and not fiat:
            raise CryptoPayValidationError("fiat is required when currency_type is 'fiat'")

        if paid_btn_name and not paid_btn_url:
            raise CryptoPayValidationError("paid_btn_url is required when paid_btn_name is specified")
        if paid_btn_url and not (paid_btn_url.startswith("https://") or paid_btn_url.startswith("http://")):
            raise CryptoPayValidationError("paid_btn_url must start with https:// or http://")

        if expires_in is not None:
            if not (_MIN_EXPIRES_IN <= expires_in <= _MAX_EXPIRES_IN):
                raise CryptoPayValidationError(
                    f"expires_in must be between {_MIN_EXPIRES_IN} and {_MAX_EXPIRES_IN}"
                )

        params: dict[str, Any] = {
            "amount": amount_str,
            "currency_type": currency_type,
            "allow_comments": allow_comments,
            "allow_anonymous": allow_anonymous,
        }

        if asset:
            params["asset"] = asset.value if isinstance(asset, CryptoAsset) else asset
        if fiat:
            params["fiat"] = fiat.value if isinstance(fiat, FiatCurrency) else fiat
        if accepted_assets:
            params["accepted_assets"] = ",".join(
                a.value if isinstance(a, CryptoAsset) else a for a in accepted_assets
            )
        if swap_to:
            params["swap_to"] = swap_to.value if isinstance(swap_to, CryptoAsset) else swap_to
        if description:
            params["description"] = description
        if hidden_message:
            params["hidden_message"] = hidden_message
        if paid_btn_name:
            params["paid_btn_name"] = (
                paid_btn_name.value if isinstance(paid_btn_name, PaidButtonName) else paid_btn_name
            )
            params["paid_btn_url"] = paid_btn_url
        if payload:
            params["payload"] = payload
        if expires_in is not None:
            params["expires_in"] = expires_in

        result = await self._request("createInvoice", params)
        return Invoice.model_validate(result)

    async def delete_invoice(self, invoice_id: int) -> bool:
        if invoice_id <= 0:
            raise CryptoPayValidationError("invoice_id must be positive")
        result = await self._request("deleteInvoice", {"invoice_id": invoice_id})
        return bool(result)

    async def create_check(
        self,
        asset: Union[CryptoAsset, str],
        amount: Union[str, float, int],
        *,
        pin_to_user_id: Optional[int] = None,
        pin_to_username: Optional[str] = None,
    ) -> Check:
        amount_str = _validate_amount(amount)
        asset_str = asset.value if isinstance(asset, CryptoAsset) else asset

        if pin_to_user_id is not None and pin_to_user_id <= 0:
            raise CryptoPayValidationError("pin_to_user_id must be positive")

        params: dict[str, Any] = {
            "asset": asset_str,
            "amount": amount_str,
        }
        if pin_to_user_id is not None:
            params["pin_to_user_id"] = pin_to_user_id
        if pin_to_username is not None:
            params["pin_to_username"] = pin_to_username.lstrip("@")

        result = await self._request("createCheck", params)
        return Check.model_validate(result)

    async def delete_check(self, check_id: int) -> bool:
        if check_id <= 0:
            raise CryptoPayValidationError("check_id must be positive")
        result = await self._request("deleteCheck", {"check_id": check_id})
        return bool(result)

    async def transfer(
        self,
        user_id: int,
        asset: Union[CryptoAsset, str],
        amount: Union[str, float, int],
        spend_id: str,
        *,
        comment: Optional[str] = None,
        disable_send_notification: bool = False,
    ) -> Transfer:
        if user_id <= 0:
            raise CryptoPayValidationError("user_id must be positive")
        amount_str = _validate_amount(amount)
        _validate_str_len(comment, _MAX_COMMENT_LEN, "comment")
        _validate_str_len(spend_id, _MAX_SPEND_ID_LEN, "spend_id")

        if not spend_id:
            raise CryptoPayValidationError("spend_id is required")

        asset_str = asset.value if isinstance(asset, CryptoAsset) else asset

        params: dict[str, Any] = {
            "user_id": user_id,
            "asset": asset_str,
            "amount": amount_str,
            "spend_id": spend_id,
            "disable_send_notification": disable_send_notification,
        }
        if comment:
            params["comment"] = comment

        result = await self._request("transfer", params)
        return Transfer.model_validate(result)

    async def get_invoices(
        self,
        *,
        asset: Optional[Union[CryptoAsset, str]] = None,
        fiat: Optional[Union[FiatCurrency, str]] = None,
        invoice_ids: Optional[list[int]] = None,
        status: Optional[Union[InvoiceStatus, str]] = None,
        offset: int = 0,
        count: int = 100,
    ) -> list[Invoice]:
        if not (_MIN_COUNT <= count <= _MAX_COUNT):
            raise CryptoPayValidationError(f"count must be between {_MIN_COUNT} and {_MAX_COUNT}")
        if offset < 0:
            raise CryptoPayValidationError("offset must be non-negative")

        params: dict[str, Any] = {"offset": offset, "count": count}
        if asset:
            params["asset"] = asset.value if isinstance(asset, CryptoAsset) else asset
        if fiat:
            params["fiat"] = fiat.value if isinstance(fiat, FiatCurrency) else fiat
        if invoice_ids:
            params["invoice_ids"] = ",".join(str(i) for i in invoice_ids)
        if status:
            params["status"] = status.value if isinstance(status, InvoiceStatus) else status

        result = await self._request("getInvoices", params)
        items = result.get("items", []) if isinstance(result, dict) else result
        return [Invoice.model_validate(item) for item in items]

    async def get_transfers(
        self,
        *,
        asset: Optional[Union[CryptoAsset, str]] = None,
        transfer_ids: Optional[list[int]] = None,
        spend_id: Optional[str] = None,
        offset: int = 0,
        count: int = 100,
    ) -> list[Transfer]:
        if not (_MIN_COUNT <= count <= _MAX_COUNT):
            raise CryptoPayValidationError(f"count must be between {_MIN_COUNT} and {_MAX_COUNT}")
        if offset < 0:
            raise CryptoPayValidationError("offset must be non-negative")

        params: dict[str, Any] = {"offset": offset, "count": count}
        if asset:
            params["asset"] = asset.value if isinstance(asset, CryptoAsset) else asset
        if transfer_ids:
            params["transfer_ids"] = ",".join(str(i) for i in transfer_ids)
        if spend_id:
            params["spend_id"] = spend_id

        result = await self._request("getTransfers", params)
        items = result.get("items", []) if isinstance(result, dict) else result
        return [Transfer.model_validate(item) for item in items]

    async def get_checks(
        self,
        *,
        asset: Optional[Union[CryptoAsset, str]] = None,
        check_ids: Optional[list[int]] = None,
        status: Optional[str] = None,
        offset: int = 0,
        count: int = 100,
    ) -> list[Check]:
        if not (_MIN_COUNT <= count <= _MAX_COUNT):
            raise CryptoPayValidationError(f"count must be between {_MIN_COUNT} and {_MAX_COUNT}")
        if offset < 0:
            raise CryptoPayValidationError("offset must be non-negative")

        params: dict[str, Any] = {"offset": offset, "count": count}
        if asset:
            params["asset"] = asset.value if isinstance(asset, CryptoAsset) else asset
        if check_ids:
            params["check_ids"] = ",".join(str(i) for i in check_ids)
        if status:
            params["status"] = status

        result = await self._request("getChecks", params)
        items = result.get("items", []) if isinstance(result, dict) else result
        return [Check.model_validate(item) for item in items]

    async def get_balance(self) -> list[Balance]:
        result = await self._request("getBalance")
        return [Balance.model_validate(item) for item in result]

    async def get_exchange_rates(self) -> list[ExchangeRate]:
        result = await self._request("getExchangeRates")
        return [ExchangeRate.model_validate(item) for item in result]

    async def get_currencies(self) -> list[Currency]:
        result = await self._request("getCurrencies")
        return [Currency.model_validate(item) for item in result]

    async def get_stats(
        self,
        *,
        start_at: Optional[datetime] = None,
        end_at: Optional[datetime] = None,
    ) -> AppStats:
        params: dict[str, Any] = {}
        if start_at:
            params["start_at"] = start_at.isoformat()
        if end_at:
            params["end_at"] = end_at.isoformat()
        result = await self._request("getStats", params)
        return AppStats.model_validate(result)
