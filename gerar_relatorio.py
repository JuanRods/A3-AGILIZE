import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from importlib import import_module

etapas = [
    ("etl",                "ETL — Extração, Transformação e Carga"),
    ("analise_descritiva", "Análise Descritiva"),
    ("visualizacoes",      "Visualizações"),
    ("analise_preditiva",  "Análise Preditiva"),
    ("dashboard",          "Painel Executivo (Dashboard)"),
    ("lgpd_arquitetura",   "Documento LGPD e Arquitetura"),
]

if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  Trabalho A3 — Análise de Dados e Big Data")
    print("  Potencial Energético — Metrô de Salvador")
    print("=" * 60 + "\n")

    for modulo, descricao in etapas:
        print(f"\n{'─' * 60}")
        print(f"  Etapa: {descricao}")
        print(f"{'─' * 60}")
        mod = import_module(modulo)
        func = getattr(mod, [f for f in dir(mod) if f.startswith("executar") or f.startswith("gerar")][0])
        func()

    print("\n" + "=" * 60)
    print("  Execução completa.")
    print("  Resultados em /dados/, /graficos/ e /relatorios/")
    print("=" * 60 + "\n")
