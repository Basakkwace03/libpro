from datetime import date
from decimal import Decimal, InvalidOperation
 
 
# ==========================================================
# CALCULATE OVERDUE DAYS
# ==========================================================
 
def calculate_overdue_days(
    due_date: date,
    calculation_date: date,
) -> int:
    """
    Returns the number of overdue days.
 
    A transaction returned on or before its due date
    has zero overdue days.
    """
 
    if due_date is None:
        raise ValueError(
            "The borrowing transaction has no due date."
        )
 
    if calculation_date is None:
        calculation_date = date.today()
 
    overdue_days = (
        calculation_date - due_date
    ).days
 
    return max(
        overdue_days,
        0,
    )
 
 
# ==========================================================
# CALCULATE FINE AMOUNT
# ==========================================================
 
def calculate_fine_amount(
    overdue_days: int,
    daily_rate,
) -> Decimal:
    """
    Calculates:
 
        overdue days x daily fine rate
 
    The returned value is rounded to two decimal places.
    """
 
    if overdue_days <= 0:
        return Decimal("0.00")
 
    try:
        rate = Decimal(
            str(daily_rate)
        )
 
    except (
        InvalidOperation,
        TypeError,
        ValueError,
    ) as error:
        raise ValueError(
            "The configured daily fine rate is invalid."
        ) from error
 
    if rate < Decimal("0"):
        raise ValueError(
            "The daily fine rate cannot be negative."
        )
 
    amount = (
        Decimal(overdue_days)
        * rate
    )
 
    return amount.quantize(
        Decimal("0.01")
    )
