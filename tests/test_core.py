"""Testes do núcleo (mapeamento, validação, CSV, pipeline). Não precisam de base de dados."""
import json
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from apps.ingestion.connectors import read_csv
from apps.ingestion.errors import FileTooLarge, MappingError
from apps.ingestion.mapping import apply_mapping, validate_mapping
from apps.ingestion.pipeline import run_pipeline

S = Path(__file__).resolve().parent.parent / "samples"
TODAY = date(2026, 12, 6)


def load(name):
    return json.loads((S / name).read_text(encoding="utf-8"))


def rows(name, mapping):
    return list(read_csv((S / name).read_bytes(), mapping))


class MappingTests(unittest.TestCase):
    def test_converte_campo_data_ramo(self):
        m = load("mapping_pt.json")
        rec = apply_mapping({"apolice": "AP-1", "segurado": "Ana", "ramo": "SAUDE",
                             "inicio": "01/03/2026", "fim": "01/03/2027", "premio": "1000"}, m)
        self.assertEqual(rec["product"], "health")
        self.assertEqual(rec["start_date"], date(2026, 3, 1))
        self.assertEqual(rec["premium_amount"], Decimal("1000.00"))
        self.assertEqual(rec["external_key"], "AP-1")

    def test_converte_moeda(self):
        m = load("mapping_usd.json")
        result = run_pipeline(rows("apolices_usd.csv", m), m, today=TODAY)
        self.assertEqual(len(result.rejected), 0)
        premiums = [r["premium_amount"] for _, r in result.accepted]
        self.assertEqual(premiums, [Decimal("225000.00"), Decimal("360450.00")])
        self.assertEqual(result.accepted[0][1]["product"], "auto")

    def test_mapeamento_invalido(self):
        with self.assertRaises(MappingError):
            validate_mapping({"fields": {"policy_number": "x"}})
        with self.assertRaises(MappingError):
            validate_mapping("não é um objeto")

    def test_mapeamento_exemplos_sao_validos(self):
        validate_mapping(load("mapping_pt.json"))
        validate_mapping(load("mapping_usd.json"))


class CsvTests(unittest.TestCase):
    def test_coluna_inexistente(self):
        m = load("mapping_pt.json")
        m["fields"]["policy_number"] = "coluna_que_nao_existe"
        with self.assertRaises(MappingError) as ctx:
            read_csv((S / "apolices_limpo.csv").read_bytes(), m)
        self.assertIn("coluna_que_nao_existe", str(ctx.exception))

    def test_ficheiro_grande(self):
        with self.assertRaises(FileTooLarge):
            read_csv(b"x" * 20, load("mapping_pt.json"), max_bytes=10)


class PipelineTests(unittest.TestCase):
    def test_caminho_feliz(self):
        m = load("mapping_pt.json")
        r = run_pipeline(rows("apolices_limpo.csv", m), m, today=TODAY)
        self.assertEqual((r.total, len(r.accepted), len(r.rejected)), (10, 10, 0))

    def test_cada_codigo_pelo_caso_certo(self):
        m = load("mapping_pt.json")
        r = run_pipeline(rows("apolices_com_erros.csv", m), m, today=TODAY)
        codes = [x["reason_code"] for x in r.rejected]
        self.assertEqual(codes, ["MISSING_FIELD", "BAD_TYPE", "BAD_DATE",
                                 "DATE_ORDER", "OUT_OF_RANGE", "UNKNOWN_PRODUCT", "DUPLICATE"])
        self.assertEqual((len(r.accepted), len(r.rejected)), (1, 7))

    def test_linhas_boas_e_mas_dao_contagens_certas(self):
        m = load("mapping_pt.json")
        r = run_pipeline(rows("apolices_com_erros.csv", m), m, today=TODAY)
        self.assertEqual(r.total, 8)

    def test_idempotencia(self):
        m = load("mapping_pt.json")
        first = run_pipeline(rows("apolices_limpo.csv", m), m, today=TODAY)
        keys = {rec["external_key"] for _, rec in first.accepted}
        second = run_pipeline(rows("apolices_limpo.csv", m), m, existing_keys=keys, today=TODAY)
        self.assertEqual(len(second.accepted), 0)
        self.assertTrue(all(x["reason_code"] == "DUPLICATE" for x in second.rejected))

    def test_estado_depende_da_data_de_fim(self):
        m = load("mapping_pt.json")
        r = run_pipeline(rows("apolices_limpo.csv", m), m, today=date(2027, 6, 15))
        states = {rec["end_date"].month: rec["status"] for _, rec in r.accepted}
        self.assertEqual(states[1], "expired")   # terminou em 01/01/2027
        self.assertEqual(states[10], "active")   # termina em 01/10/2027


if __name__ == "__main__":
    unittest.main()
