from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.types import Integer, TypeDecorator

_TWO_PLACES = Decimal("0.01")


class CurrencyDecimal(TypeDecorator[Decimal]):
    """Stores fixed-point currency as integer minor units (paise/cents) in SQLite.

    Exposes exact `Decimal` values in Python and prevents floating-point drift.
    """

    impl = Integer
    cache_ok = True

    def process_bind_param(self, value: Decimal | int | str | None, dialect: object) -> int | None:
        if value is None:
            return None
        if isinstance(value, float):
            raise TypeError("Currency values must not use float; pass Decimal, int, or str.")
        decimal_value = Decimal(value) if not isinstance(value, Decimal) else value
        quantized = decimal_value.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)
        return int(quantized * 100)

    def process_result_value(self, value: int | None, dialect: object) -> Decimal | None:
        if value is None:
            return None
        return (Decimal(value) / Decimal(100)).quantize(_TWO_PLACES)
