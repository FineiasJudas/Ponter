"""Aplica o mapeamento (config JSON) a uma linha crua e produz campos canónicos em texto.

Aqui só se traduz e converte. A validação das regras de negócio fica em validation.py.
"""
from datetime import datetime
from decimal import Decimal, InvalidOperation

from .errors import MappingError, RecordError

CANONICAL_FIELDS = ("policy_number", "holder_name", "product", "start_date", "end_date", "premium_amount")


MISSING = object()


def lookup(record: dict, path: str, default=None):
    """Valor de uma chave; aceita caminhos com ponto ('titular.nome') para JSON aninhado."""
    if path in record:
        return record[path]
    cur = record
    for part in path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return default
    return cur


def _column_of(spec):
    return spec if isinstance(spec, str) else spec.get("column")


def validate_mapping(mapping: dict) -> None:
    """Verifica a estrutura do mapeamento. Levanta MappingError com mensagem útil (HTTP 422)."""
    if not isinstance(mapping, dict) or not isinstance(mapping.get("fields"), dict):
        raise MappingError("O mapeamento precisa de um objeto 'fields'.")
    fields = mapping["fields"]
    missing = [f for f in CANONICAL_FIELDS if f not in fields]
    if missing:
        raise MappingError(f"Campos canónicos sem mapeamento: {', '.join(missing)}.")
    for name, spec in fields.items():
        if not _column_of(spec):
            raise MappingError(f"O campo '{name}' não indica a coluna de origem.")
    cur = mapping.get("currency")
    if cur is not None:
        try:
            if Decimal(str(cur["rate"])) <= 0:
                raise MappingError("A taxa de câmbio tem de ser positiva.")
        except (KeyError, InvalidOperation):
            raise MappingError("'currency' precisa de 'rate' numérica.")
    rest = mapping.get("rest")
    if rest is not None:
        url = rest.get("url") if isinstance(rest, dict) else None
        if url is not None and not (isinstance(url, str) and url.startswith(("http://", "https://"))):
            raise MappingError("'rest.url' tem de começar por http:// ou https://.")
    keys = mapping.get("key_fields", ["policy_number"])
    unknown = [k for k in keys if k not in fields]
    if unknown:
        raise MappingError(f"key_fields desconhecidos: {', '.join(unknown)}.")


def required_columns(mapping: dict) -> list[str]:
    return [_column_of(spec) for spec in mapping["fields"].values()]


def check_columns(header: list[str], mapping: dict) -> None:
    """Coluna em falta no ficheiro = erro estrutural, com o nome da coluna."""
    missing = [c for c in required_columns(mapping) if c not in header]
    if missing:
        raise MappingError(f"Coluna(s) em falta no ficheiro: {', '.join(missing)}.")


def _parse_date(value: str, fmt: str):
    try:
        return datetime.strptime(value.strip(), fmt).date()
    except (ValueError, AttributeError):
        raise RecordError("BAD_DATE", f"'{value}' não corresponde ao formato {fmt}.")


def apply_mapping(row: dict, mapping: dict) -> dict:
    """Devolve um dict canónico. Levanta RecordError para problemas de UM registo."""
    fields = mapping["fields"]
    out: dict = {}

    for name, spec in fields.items():
        raw = lookup(row, _column_of(spec))
        raw = "" if raw is None else str(raw).strip()
        if isinstance(spec, dict) and "map" in spec:
            # traduzir ramo; se não existir na tabela, fica o valor original em minúsculas
            raw = spec["map"].get(raw.upper(), raw.lower()) if raw else raw
        out[name] = raw

    # campos de texto obrigatórios (MISSING_FIELD)
    for name in ("policy_number", "holder_name"):
        if not out[name]:
            raise RecordError("MISSING_FIELD", f"Campo '{name}' vazio.")

    # datas
    for name in ("start_date", "end_date"):
        spec = fields[name]
        fmt = spec.get("format", "%Y-%m-%d") if isinstance(spec, dict) else "%Y-%m-%d"
        out[name] = _parse_date(out[name], fmt)

    # prémio + moeda
    try:
        premium = Decimal(out["premium_amount"].replace(",", "."))
    except InvalidOperation:
        raise RecordError("BAD_TYPE", f"Prémio '{out['premium_amount']}' não é numérico.")
    cur = mapping.get("currency")
    if cur and cur.get("from") != cur.get("to"):
        premium = premium * Decimal(str(cur["rate"]))
    out["premium_amount"] = premium.quantize(Decimal("0.01"))

    keys = mapping.get("key_fields", ["policy_number"])
    out["external_key"] = "|".join(str(out[k]) for k in keys)
    return out
