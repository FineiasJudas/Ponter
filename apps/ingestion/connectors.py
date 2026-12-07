import csv
import io
from collections.abc import Iterator

from .errors import FileTooLarge, MappingError
from .mapping import check_columns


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
