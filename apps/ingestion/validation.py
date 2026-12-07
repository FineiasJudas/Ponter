from datetime import date
from decimal import Decimal

from .errors import RecordError

ALLOWED_PRODUCTS = {"auto", "health", "home", "life"}
MAX_PREMIUM = Decimal(100000000)  # AOA


def validate_policy(rec: dict, today: date | None = None) -> dict:
    """Regras de negócio sobre um registo já mapeado. Devolve o registo com 'status'."""
    today = today or date.today()

    if rec["product"] not in ALLOWED_PRODUCTS:
        raise RecordError("UNKNOWN_PRODUCT", f"Ramo '{rec['product']}' fora da lista permitida.")
    if rec["end_date"] <= rec["start_date"]:
        raise RecordError("DATE_ORDER", "Data de fim anterior ou igual à de início.")
    if rec["premium_amount"] <= 0 or rec["premium_amount"] > MAX_PREMIUM:
        raise RecordError("OUT_OF_RANGE", f"Prémio {rec['premium_amount']} AOA fora do intervalo plausível.")

    # a data de fim decide o estado: nunca se marca ativa uma apólice já expirada
    rec = dict(rec)
    rec["status"] = "active" if rec["end_date"] >= today else "expired"
    return rec
