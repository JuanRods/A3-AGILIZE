import pandas as pd
import numpy as np
import os

DADOS = os.path.join(os.path.dirname(__file__), "dados", "metro_limpo.parquet")
ESTACOES_FOCO = ["Acesso Norte", "Pirajá", "Pernambués"]

BNDES_MAIO_2023 = {
    "Acesso Norte": 30711,
    "Pirajá": 39733,
    "Pernambués": 15739,
}


def carregar(caminho: str) -> pd.DataFrame:
    return pd.read_parquet(caminho)


def tabela_anual_sistema(df: pd.DataFrame) -> pd.DataFrame:
    por_ano = (
        df.groupby("ano", as_index=False)
        .agg(
            dias=("data", "nunique"),
            embarques=("embarques", "sum"),
        )
    )
    por_ano["media_dia"] = (por_ano["embarques"] / por_ano["dias"]).round(0).astype(int)
    energia_j_por_embarque = 0.94
    por_ano["energia_tokio_kwh"] = (
        por_ano["embarques"] * energia_j_por_embarque / 3_600_000
    ).round(2)
    por_ano = por_ano.rename(
        columns={
            "ano": "Ano",
            "dias": "Dias",
            "embarques": "Embarques",
            "media_dia": "Média/dia",
            "energia_tokio_kwh": "Ref. Tóquio (kWh)",
        }
    )
    return por_ano


def tabela_media_estacoes(df: pd.DataFrame) -> pd.DataFrame:
    foco = df[df["station_name"].isin(ESTACOES_FOCO)].copy()

    periodos = {
        "2025": foco[foco["ano"] == 2025],
        "Jan–Mar 2026": foco[(foco["ano"] == 2026) & (foco["mes"].isin([1, 2, 3]))],
    }

    linhas = []
    for estacao in ESTACOES_FOCO:
        linha = {"Estação": estacao}
        linha["Maio/2023 (BNDES)"] = BNDES_MAIO_2023[estacao]
        for label, subset in periodos.items():
            dados_est = subset[subset["station_name"] == estacao]["embarques"]
            media = int(dados_est.mean()) if len(dados_est) > 0 else np.nan
            linha[label] = media
        linhas.append(linha)

    return pd.DataFrame(linhas)


def tabela_energia_cenarios(df: pd.DataFrame,
                             passo_m: float = 0.75,
                             energia_j: float = 3.0,
                             rendimento: float = 0.75,
                             extensao_m: float = 100.0) -> pd.DataFrame:
    passos = extensao_m / passo_m
    wh_por_travessia = (passos * energia_j * rendimento) / 3600

    periodo = df[(df["ano"] == 2026) & (df["mes"].isin([1, 2, 3]))]
    foco = periodo[periodo["station_name"].isin(ESTACOES_FOCO)]
    medias = foco.groupby("station_name")["embarques"].mean()

    linhas = []
    for estacao in ESTACOES_FOCO:
        media = medias.get(estacao, np.nan)
        linha = {"Estação": estacao}
        for pct, label in [(0.25, "25%"), (0.50, "50%"), (1.00, "100%")]:
            kwh = (media * pct * wh_por_travessia) / 1000
            linha[f"{label} (kWh/dia)"] = round(kwh, 3)
        linhas.append(linha)

    return pd.DataFrame(linhas)


def tabela_pernambues_extensoes(travessias_dia: int = 15000,
                                 passo_m: float = 0.75,
                                 energia_j: float = 3.0,
                                 rendimento: float = 0.75) -> pd.DataFrame:
    linhas = []
    for extensao in [25, 50, 100]:
        passos = extensao / passo_m
        bruto_j = travessias_dia * passos * energia_j
        bruto_kwh = bruto_j / 3_600_000
        util_kwh = bruto_kwh * rendimento
        linhas.append({
            "Percurso ativo (m)": extensao,
            "Passos/travessia": round(passos, 1),
            "Energia bruta (kWh/dia)": round(bruto_kwh, 3),
            "Energia útil (kWh/dia)": round(util_kwh, 3),
        })
    return pd.DataFrame(linhas)


def estatisticas_por_estacao(df: pd.DataFrame) -> pd.DataFrame:
    foco = df[df["station_name"].isin(ESTACOES_FOCO)]
    stats = (
        foco.groupby("station_name")["embarques"]
        .agg(["mean", "median", "std", "min", "max", "count"])
        .round(0)
        .astype(int)
        .rename(columns={
            "mean": "Média",
            "median": "Mediana",
            "std": "Desvio padrão",
            "min": "Mínimo",
            "max": "Máximo",
            "count": "Observações",
        })
        .reset_index()
        .rename(columns={"station_name": "Estação"})
    )
    return stats


def sazonalidade_mensal(df: pd.DataFrame) -> pd.DataFrame:
    foco = df[df["station_name"].isin(ESTACOES_FOCO)].copy()
    tabela = (
        foco.groupby(["station_name", "ano", "mes"])["embarques"]
        .mean()
        .round(0)
        .astype(int)
        .reset_index()
        .rename(columns={"station_name": "Estação", "embarques": "Média embarques/dia"})
    )
    return tabela


def executar_analise():
    print("=" * 60)
    print("Análise Descritiva — Metrô de Salvador")
    print("=" * 60)

    df = carregar(DADOS)

    print("\n[Tabela 1] Embarques anuais e referência Tóquio")
    t1 = tabela_anual_sistema(df)
    print(t1.to_string(index=False))

    print("\n[Tabela 2] Média de embarques nas três estações por período")
    t2 = tabela_media_estacoes(df)
    print(t2.to_string(index=False))

    print("\n[Tabela 3] Energia útil por estação — jan–mar 2026 (100 m)")
    t3 = tabela_energia_cenarios(df)
    print(t3.to_string(index=False))

    print("\n[Tabela 4] Dimensionamento Pernambués–Salvador Shopping")
    t4 = tabela_pernambues_extensoes()
    print(t4.to_string(index=False))

    print("\n[Estatísticas] Distribuição completa por estação")
    t5 = estatisticas_por_estacao(df)
    print(t5.to_string(index=False))

    saida = os.path.join(os.path.dirname(__file__), "relatorios")
    os.makedirs(saida, exist_ok=True)

    for nome, tabela in [
        ("tabela_anual.csv", t1),
        ("tabela_medias_estacoes.csv", t2),
        ("tabela_energia_cenarios.csv", t3),
        ("tabela_pernambues.csv", t4),
        ("estatisticas_estacoes.csv", t5),
    ]:
        tabela.to_csv(os.path.join(saida, nome), index=False, encoding="utf-8-sig")

    print("\n[OK] Tabelas salvas em /relatorios/")
    return df, t1, t2, t3, t4


if __name__ == "__main__":
    executar_analise()
