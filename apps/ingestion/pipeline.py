"""Orquestra mapear + validar para uma sequência de linhas, sem tocar na base de dados.

Devolve aceites e rejeitados em memória; services.py (Django) grava tudo numa transação.
A deteção de DUPLICATE dentro do próprio ficheiro faz-se aqui; contra a BD faz-se no serviço.
"""
from dataclasses import dataclass, field
from datetime import date

from .errors import RecordError
from .mapping import apply_mapping
from .validation import validate_policy


@dataclass
class PipelineResult:
    accepted: list[tuple[int, dict]] = field(default_factory=list)
    rejected: list[dict] = field(default_factory=list)  # raw, reason_code, reason_detail, line_number

    @property
    def total(self) -> int:
        return len(self.accepted) + len(self.rejected)


def run_pipeline(rows, mapping: dict, existing_keys: set[str] | None = None,
                 today: date | None = None) -> PipelineResult:
    seen = set(existing_keys or ())
    result = PipelineResult()
    for line_number, raw in rows:
        try:
            rec = validate_policy(apply_mapping(raw, mapping), today)
            if rec["external_key"] in seen:
                raise RecordError("DUPLICATE", f"A chave '{rec['external_key']}' já existe para esta fonte.")
            seen.add(rec["external_key"])
            result.accepted.append((line_number, rec))
        except RecordError as e:
            result.rejected.append({"raw": raw, "reason_code": e.code,
                                    "reason_detail": e.detail, "line_number": line_number})
    return result
