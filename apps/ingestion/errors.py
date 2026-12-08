class RecordError(Exception):
    """Erro de UM registo: vai para RejectedRecord, o lote continua."""

    def __init__(self, code: str, detail: str):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


class MappingError(Exception):
    """Erro estrutural (coluna em falta, mapeamento inválido): lote failed, nada é gravado."""


class FileTooLarge(Exception):
    """Ficheiro acima do limite: recusado antes de criar lote (HTTP 413)."""


class SourceUnavailable(Exception):
    """A fonte externa não respondeu ou respondeu com erro HTTP: lote failed com o motivo (HTTP 502)."""
