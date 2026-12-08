"""Gera ficheiros de demonstração com datas relativas a HOJE (para o estado ativa/expirada e
'a expirar' fazerem sentido no dia do teste).

    python3 samples/gerar_demo.py            # cria samples/apolices_demo.csv
    python3 samples/gerar_demo.py --grande   # cria também samples/apolices_grande.csv (> 5 MB, para o erro 413)
"""
import csv
import sys
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
HOJE = date.today()
HEAD = ["apolice", "segurado", "ramo", "inicio", "fim", "premio"]


def d(offset):
    return (HOJE + timedelta(days=offset)).strftime("%d/%m/%Y")


# (apólice, segurado, ramo, início, fim, prémio) -> início/fim em dias relativos a hoje
VALIDAS = [
    ("AP-5001", "Ana Silva", "AUTO", -300, 10, 180000),
    ("AP-5002", "Bruno Costa", "SAUDE", -340, 25, 95000),
    ("AP-5003", "Carla Mendes", "HABITACAO", -320, 45, 240000),
    ("AP-5004", "David Neto", "VIDA", -165, 200, 310000),
    ("AP-5005", "Elisa Fonseca", "AUTO", +0, 400, 150000),
    ("AP-5006", "Fábio Lopes", "AUTO", -500, -5, 175000),
    ("AP-5007", "Graça Tavares", "SAUDE", -700, -60, 88000),
    ("AP-5008", "Hélder Pinto", "HABITACAO", -366, -1, 260000),
    ("AP-5009", "Inês Cardoso", "VIDA", -335, 30, 405000),
    ("AP-5010", "João Matos", "AUTO", -275, 90, 199000),
    ("AP-5011", "Ana Silva", "SAUDE", -245, 120, 120000),
    ("AP-5012", "Bruno Costa", "AUTO", +0, 365, 210000),
]
# linhas más: uma de cada tipo de problema
MAS = [
    ("AP-5013", "Kátia Sousa", "AUTO", "32/13/2026", d(100), 150000),    # BAD_DATE
    ("AP-5014", "Lino Faria", "SAUDE", d(-10), d(355), 0),              # OUT_OF_RANGE
    ("AP-5015", "Mara Dias", "MOTA", d(-10), d(355), 90000),            # UNKNOWN_PRODUCT
    ("AP-5001", "Ana Silva", "AUTO", d(-300), d(10), 180000),           # DUPLICATE
]


def escrever(nome, linhas):
    with open(AQUI / nome, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEAD)
        w.writerows(linhas)


def main():
    linhas = [(a, s, r, d(i), d(f), p) for a, s, r, i, f, p in VALIDAS] + MAS
    escrever("apolices_demo.csv", linhas)
    print(f"apolices_demo.csv: {len(linhas)} linhas (datas relativas a {HOJE:%d/%m/%Y})")
    if "--grande" in sys.argv:
        grande = [(f"GR-{i:06d}", f"Cliente {i}", "AUTO", d(-30), d(335), 100000 + i) for i in range(90000)]
        escrever("apolices_grande.csv", grande)
        mb = (AQUI / "apolices_grande.csv").stat().st_size / 1024 / 1024
        print(f"apolices_grande.csv: {mb:.1f} MB")


if __name__ == "__main__":
    main()
