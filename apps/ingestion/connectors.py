import csv
import io
import json
from collections.abc import Iterator
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .errors import FileTooLarge, MappingError, SourceUnavailable
from .mapping import MISSING, check_columns, lookup, required_columns


def read_csv(data: bytes, mapping: dict, max_bytes: int = 5 * 1024 * 1024) -> Iterator[tuple[int, dict]]:
    """Gera (numero_da_linha, linha). Falha cedo se o ficheiro for grande ou faltarem colunas.

    A verificação é feita ANTES de devolver o primeiro registo, para o erro ser estrutural.
    """
    if len(data) > max_bytes:
        raise FileTooLarge(f"Ficheiro acima de {max_bytes // (1024 * 1024)} MB.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise MappingError("O ficheiro não está em UTF-8.")
    if not text.strip():
        raise MappingError("Ficheiro vazio.")

    try:  # o Excel em português costuma exportar com ';'
        dialect = csv.Sniffer().sniff(text[:2048], delimiters=",;")
    except csv.Error:
        dialect = csv.excel
    reader = csv.DictReader(io.StringIO(text), dialect=dialect)
    check_columns(reader.fieldnames or [], mapping)
    return ((i, row) for i, row in enumerate(reader, start=2))  # linha 1 = cabeçalho


def records_from_payload(payload) -> list:
    """Aceita uma lista de objetos, ou {"records": [...]}."""
    if isinstance(payload, dict) and isinstance(payload.get("records"), list):
        return payload["records"]
    if isinstance(payload, list):
        return payload
    raise MappingError('O JSON tem de ser uma lista de objetos ou {"records": [...]}.')


def read_json(payload, mapping: dict) -> Iterator[tuple[int, dict]]:
    """Gera (posição_no_array, registo). Erros estruturais levantam-se antes do primeiro registo."""
    records = records_from_payload(payload)
    if not records:
        raise MappingError("A lista de registos está vazia.")
    for i, rec in enumerate(records, start=1):
        if not isinstance(rec, dict):
            raise MappingError(f"O elemento {i} não é um objeto JSON.")
    missing = [c for c in required_columns(mapping)
               if all(lookup(r, c, MISSING) is MISSING for r in records)]
    if missing:
        raise MappingError(f"Campo(s) em falta no JSON: {', '.join(missing)}.")
    return ((i, rec) for i, rec in enumerate(records, start=1))


def fetch_json(url: str, max_bytes: int = 5 * 1024 * 1024, timeout: int = 10):
    """Vai buscar JSON a uma fonte REST. Fonte em baixo = SourceUnavailable com o código HTTP."""
    parsed = urlparse(url or "")
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise MappingError("URL da fonte inválido (usa http:// ou https://).")
    try:
        with urlopen(Request(url, headers={"Accept": "application/json"}), timeout=timeout) as resp:
            body = resp.read(max_bytes + 1)
    except HTTPError as e:  # tem de vir antes de URLError (é subclasse)
        raise SourceUnavailable(f"A fonte respondeu HTTP {e.code}.")
    except (URLError, OSError) as e:
        raise SourceUnavailable(f"Não foi possível contactar a fonte: {getattr(e, 'reason', e)}")
    if len(body) > max_bytes:
        raise MappingError("A resposta da fonte excede o limite de tamanho.")
    try:
        return json.loads(body.decode("utf-8-sig"))
    except ValueError:
        raise MappingError("A fonte não devolveu JSON válido.")
