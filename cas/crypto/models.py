from enum import Enum
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class CryptoAsset(str, Enum):
    USDT = "USDT"
    TON = "TON"
    BTC = "BTC"
    ETH = "ETH"
    LTC = "LTC"
    BNB = "BNB"
    TRX = "TRX"
    USDC = "USDC"


class FiatCurrency(str, Enum):
    USD = "USD"
    EUR = "EUR"
    RUB = "RUB"
    BYN = "BYN"
    UAH = "UAH"
    GBP = "GBP"
    CNY = "CNY"
    KZT = "KZT"
    UZS = "UZS"
    GEL = "GEL"
    TRY = "TRY"
    AMD = "AMD"
    THB = "THB"
    INR = "INR"
    BRL = "BRL"
    IDR = "IDR"
    AZN = "AZN"
    AED = "AED"
    PLN = "PLN"
    ILS = "ILS"


class PaidButtonName(str, Enum):
    VIEW_ITEM = "viewItem"
    OPEN_CHANNEL = "openChannel"
    OPEN_BOT = "openBot"
    CALLBACK = "callback"


class InvoiceStatus(str, Enum):
    ACTIVE = "active"
    PAID = "paid"
    EXPIRED = "expired"


class CurrencyType(str, Enum):
    CRYPTO = "crypto"
    FIAT = "fiat"


class Application(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    app_id: int = Field(alias="app_id")
    name: str
    payment_processing_bot_username: str


class Invoice(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    invoice_id: int
    hash: str
    currency_type: CurrencyType
    asset: Optional[str] = None
    fiat: Optional[str] = None
    accepted_assets: Optional[str] = None
    amount: str
    paid_asset: Optional[str] = None
    paid_amount: Optional[str] = None
    paid_fiat_rate: Optional[str] = None
    fee_asset: Optional[str] = None
    fee_amount: Optional[float] = None
    pay_url: Optional[str] = None
    bot_invoice_url: str
    mini_app_invoice_url: Optional[str] = None
    web_app_invoice_url: Optional[str] = None
    description: Optional[str] = None
    status: InvoiceStatus
    swap_to: Optional[str] = None
    is_swapped: Optional[bool] = None
    swapped_uid: Optional[str] = None
    swapped_to: Optional[str] = None
    swapped_rate: Optional[str] = None
    swapped_output: Optional[str] = None
    swapped_usd_amount: Optional[str] = None
    swapped_usd_rate: Optional[str] = None
    created_at: datetime
    paid_usd_rate: Optional[str] = None
    allow_comments: bool = True
    allow_anonymous: bool = True
    expiration_date: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    paid_anonymously: Optional[bool] = None
    comment: Optional[str] = None
    payload: Optional[str] = None
    hidden_message: Optional[str] = None


class Transfer(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    transfer_id: int
    user_id: int
    asset: str
    amount: str
    spend_id: str
    status: str
    created_at: datetime
    comment: Optional[str] = None
    hidden_message: Optional[str] = None


class Check(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    check_id: int
    hash: str
    asset: str
    amount: str
    status: str
    created_at: datetime
    activated_at: Optional[datetime] = None
    pin_to_user_id: Optional[int] = None
    pin_to_username: Optional[str] = None


class Balance(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    currency: str
    available: str
    blocked: Optional[str] = None


class ExchangeRate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    source: str
    target: str
    rate: str


class Currency(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    is_fiat: bool
    is_crypto: bool
    name: str
    decimals: int
    fullname: str


class AppStats(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    volume_usd: str
    profit_usd: str
    profit_percent: float
    referrals_count: int = Field(default=0)
    invoices_count: int = Field(default=0)
    transfers_count: int = Field(default=0)
    checks_count: int = Field(default=0)


class WebhookUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    update_id: int
    update_type: str
    request_date: datetime
    payload: Invoice
