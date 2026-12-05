from dataclasses import dataclass
from decimal import Decimal
from typing import Optional
from datetime import date


@dataclass(frozen=True)
class Transaction:
    """
    Represents a single transaction.
    """
    id: Optional[int] = None
    account_id: Optional[int] = None
    security_id: Optional[int] = None
    import_history_id: Optional[int] = None

    symbol: str = ""

    run_date: Optional[date] = None
    settlement_date: Optional[date] = None

    action: str = ""
    trade_type: Optional[str] = None
    purpose: str = ""

    price: Optional[Decimal] = None
    quantity: Optional[Decimal] = None
    commission: Optional[Decimal] = None
    fees: Optional[Decimal] = None
    accrued_interest: Optional[Decimal] = None
    amount: Decimal = Decimal("0")
    cash_balance: Optional[Decimal] = None