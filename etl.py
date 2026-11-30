import pandas as pd
import numpy as np
import os

DADOS_CSV = os.path.join(
    os.path.dirname(__file__),
    "..", "dataverse_files", "emb_diarios.csv"
)
SAIDA = os.path.join(os.path.dirname(__file__), "dados")


def carregar_dados_brutos(caminho: str) -> pd.DataFrame:
    df = pd.read_csv(caminho, parse_dates=["data"])
    return df


def filtrar_metro_bahia(df: pd.DataFrame) -> pd.DataFrame:
    mascara = (df["business_unit"] == "Metrô Bahia") & (df["tipo_embarque"] == "Bloqueio")
    metro = df[mascara].copy()
    metro = metro.dropna(subset=["station_name"])
    return metro


def recortar_periodo(df: pd.DataFrame, inicio: str, fim: str) -> pd.DataFrame:
    return df[(df["data"] >= inicio) & (df["data"] <= fim)].copy()


def validar_unicidade(df: pd.DataFrame) -> bool:
    duplicatas = df.duplicated(subset=["station_name", "data"])
    n = duplicatas.sum()
    if n > 0:
        print(f"  Atenção: {n} pares estação-data duplicados encontrados.")
    return n == 0


def enriquecer_colunas(df: pd.DataFrame) -> pd.DataFrame:
    df["ano"] = df["data"].dt.year
    df["mes"] = df["data"].dt.month
    df["dia_semana"] = df["data"].dt.dayofweek
    df["dia_semana_nome"] = df["data"].dt.day_name()
    df["trimestre"] = df["data"].dt.quarter
    df["eh_fim_de_semana"] = df["dia_semana"].isin([5, 6])
    return df


def calcular_energia(df: pd.DataFrame,
                     passo_m: float = 0.75,
                     energia_por_passo_j: float = 3.0,
                     rendimento: float = 0.75,
                     extensao_m: float = 100.0,
                     frac_travessia: float = 1.0) -> pd.DataFrame:
    passos_por_travessia = extensao_m / passo_m
    energia_util_wh_por_travessia = (passos_por_travessia * energia_por_passo_j * rendimento) / 3600

    df["travessias_estimadas"] = df["embarques"] * frac_travessia
    df["energia_util_wh"] = df["travessias_estimadas"] * energia_util_wh_por_travessia
    df["energia_util_kwh"] = df["energia_util_wh"] / 1000

    energia_tokio_wh_por_passagem = 0.94 / 3600
    df["energia_tokio_kwh"] = df["embarques"] * energia_tokio_wh_por_passagem / 1000

    return df


def salvar_parquet(df: pd.DataFrame, nome: str, destino: str):
    caminho = os.path.join(destino, nome)
    df.to_parquet(caminho, index=False)
    print(f"  Salvo: {caminho}  ({len(df):,} linhas)")


def executar_etl():
    print("=" * 60)
    print("ETL — Embarques Metrô de Salvador")
    print("=" * 60)

    print("\n[1/5] Carregando dados brutos...")
    df_raw = carregar_dados_brutos(DADOS_CSV)
    print(f"  Total de registros: {len(df_raw):,}")

    print("\n[2/5] Filtrando Metrô Bahia / Bloqueio...")
    df_metro = filtrar_metro_bahia(df_raw)
    print(f"  Registros após filtro: {len(df_metro):,}")
    print(f"  Estações: {sorted(df_metro['station_name'].unique())}")

    print("\n[3/5] Recortando período (jan/2023 – mar/2026)...")
    df_recortado = recortar_periodo(df_metro, "2023-01-01", "2026-03-31")
    print(f"  Registros no período: {len(df_recortado):,}")

    print("\n[4/5] Validando unicidade de pares estação-data...")
    validar_unicidade(df_recortado)

    print("\n[5/5] Enriquecendo colunas e calculando energia estimada...")
    df_final = enriquecer_colunas(df_recortado)
    df_final = calcular_energia(df_final)

    os.makedirs(SAIDA, exist_ok=True)
    salvar_parquet(df_final, "metro_limpo.parquet", SAIDA)

    df_full = enriquecer_colunas(df_metro)
    df_full = calcular_energia(df_full)
    salvar_parquet(df_full, "metro_completo.parquet", SAIDA)

    print("\n[OK] ETL concluído.")
    return df_final


if __name__ == "__main__":
    executar_etl()
