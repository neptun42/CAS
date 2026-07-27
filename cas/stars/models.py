from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class StarsInvoice(BaseModel):
    """Parameters for creating a Telegram Stars invoice."""

    model_config = ConfigDict(populate_by_name=True)

    title: str = Field(..., max_length=32)
    description: str = Field(..., max_length=1024)
    prices: list[dict] = Field(..., min_length=1)
    payload: str = Field(..., max_length=4096)
    start_parameter: Optional[str] = None
    photo_url: Optional[str] = None
    provider_token: str = ""  # Empty for digital goods (Stars)


class StarsPaymentResult(BaseModel):
    """Result of a Stars payment."""

    model_config = ConfigDict(populate_by_name=True)

    success: bool
    charge_id: Optional[str] = None
    user_id: Optional[int] = None
    amount: Optional[int] = None
    error: Optional[str] = None
