import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import os
import warnings

warnings.filterwarnings("ignore")

DADOS = os.path.join(os.path.dirname(__file__), "dados", "metro_limpo.parquet")
GRAFICOS = os.path.join(os.path.dirname(__file__), "graficos")
RELATORIOS = os.path.join(os.path.dirname(__file__), "relatorios")
ESTACOES_FOCO = ["Acesso Norte", "PirajÃ¡", "PernambuÃ©s"]


def carregar(caminho: str) -> pd.DataFrame:
    return pd.read_parquet(caminho)


def preparar_serie_mensal(df: pd.DataFrame, estacao: str, inicio: str = "2024-07-01") -> pd.DataFrame:
    dados = df[(df["station_name"] == estacao) & (df["data"] >= inicio)].copy()
    dados["mes_ano"] = dados["data"].dt.to_period("M").dt.to_timestamp()
    mensal = dados.groupby("mes_ano")["embarques"].mean().reset_index()
    mensal = mensal.sort_values("mes_ano")
    mensal["t"] = np.arange(len(mensal))
    mensal["mes"] = mensal["mes_ano"].dt.month
    for m in range(1, 13):
        mensal[f"mes_{m}"] = (mensal["mes"] == m).astype(int)
    return mensal


def treinar_modelo(mensal: pd.DataFrame):
    colunas = ["t"] + [f"mes_{m}" for m in range(2, 13)]
    X = mensal[colunas].values
    y = mensal["embarques"].values
    modelo = LinearRegression()
    modelo.fit(X, y)
    return modelo, colunas


def projetar(modelo, colunas: list, ultimo_t: int, n_meses: int, ultima_data: pd.Timestamp) -> pd.DataFrame:
    linhas = []
    for i in range(1, n_meses + 1):
        t = ultimo_t + i
        data = ultima_data + pd.DateOffset(months=i)
        mes = data.month
        row = {"t": t, "mes_ano": data}
        for col in colunas:
            if col == "t":
                row[col] = t
            elif col.startswith("mes_"):
                m = int(col.split("_")[1])
                row[col] = int(mes == m)
        linhas.append(row)
    proj = pd.DataFrame(linhas)
    X_proj = proj[colunas].values
    proj["embarques_proj"] = modelo.predict(X_proj).clip(min=0)
    return proj


def avaliar_modelo(modelo, mensal: pd.DataFrame, colunas: list) -> dict:
    X = mensal[colunas].values
    y = mensal["embarques"].values
    y_pred = modelo.predict(X)
    mae = mean_absolute_error(y, y_pred)
    mape = mean_absolute_percentage_error(y, y_pred) * 100
    r2 = modelo.score(X, y)
    return {"MAE": round(mae, 1), "MAPE (%)": round(mape, 2), "RÂ²": round(r2, 4)}


def fig_previsao(mensal: pd.DataFrame, proj: pd.DataFrame, estacao: str, cor: str):
    passo_m = 0.75
    energia_j = 3.0
    rendimento = 0.75
    passos = 100.0 / passo_m
    wh_por_travessia = (passos * energia_j * rendimento) / 3600

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=False)

    ax1.plot(mensal["mes_ano"], mensal["embarques"],
             color=cor, linewidth=1.8, label="HistÃ³rico")
    ax1.plot(proj["mes_ano"], proj["embarques_proj"],
             color=cor, linestyle="--", linewidth=1.8, alpha=0.8, label="ProjeÃ§Ã£o")
    ax1.axvline(mensal["mes_ano"].iloc[-1], color="gray", linestyle=":", linewidth=1.2)
    ax1.set_title(f"{estacao} â€” Embarques histÃ³ricos e projeÃ§Ã£o (12 meses)", fontsize=12)
    ax1.set_ylabel("Embarques mÃ©dios/dia", fontsize=10)
    ax1.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))
    ax1.legend(frameon=False)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)

    proj_energia = proj.copy()
    proj_energia["kwh_50pct"] = proj_energia["embarques_proj"] * 0.5 * wh_por_travessia / 1000
    hist_energia = mensal.copy()
    hist_energia["kwh_50pct"] = hist_energia["embarques"] * 0.5 * wh_por_travessia / 1000

    ax2.plot(hist_energia["mes_ano"], hist_energia["kwh_50pct"],
             color=cor, linewidth=1.8, label="HistÃ³rico")
    ax2.plot(proj_energia["mes_ano"], proj_energia["kwh_50pct"],
             color=cor, linestyle="--", linewidth=1.8, alpha=0.8, label="ProjeÃ§Ã£o")
    ax2.axvline(mensal["mes_ano"].iloc[-1], color="gray", linestyle=":", linewidth=1.2)
    ax2.set_title(f"{estacao} â€” Energia Ãºtil estimada/dia (50% travessias, 100 m)", fontsize=12)
    ax2.set_ylabel("kWh/dia", fontsize=10)
    ax2.legend(frameon=False)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    os.makedirs(GRAFICOS, exist_ok=True)
    nome = f"previsao_{estacao.lower().replace(' ', '_')}.png"
    fig.savefig(os.path.join(GRAFICOS, nome), bbox_inches="tight")
    plt.close(fig)
    print(f"  GrÃ¡fico salvo: {nome}")


def executar_preditiva():
    print("=" * 60)
    print("AnÃ¡lise Preditiva â€” MetrÃ´ de Salvador")
    print("=" * 60)

    df = carregar(DADOS)
    cores = {"Acesso Norte": "#1f77b4", "PirajÃ¡": "#ff7f0e", "PernambuÃ©s": "#2ca02c"}

    resultados = []
    projecoes_completas = []

    for estacao in ESTACOES_FOCO:
        print(f"\n  EstaÃ§Ã£o: {estacao}")
        mensal = preparar_serie_mensal(df, estacao)
        modelo, colunas = treinar_modelo(mensal)
        metricas = avaliar_modelo(modelo, mensal, colunas)
        print(f"    MAE={metricas['MAE']:,.0f}  MAPE={metricas['MAPE (%)']:.1f}%  RÂ²={metricas['RÂ²']:.4f}")

        ultimo_t = int(mensal["t"].max())
        ultima_data = mensal["mes_ano"].max()
        proj = projetar(modelo, colunas, ultimo_t, 12, ultima_data)

        fig_previsao(mensal, proj, estacao, cores[estacao])

        passo_m = 0.75
        energia_j = 3.0
        rendimento = 0.75
        passos = 100.0 / passo_m
        wh_por_trav = (passos * energia_j * rendimento) / 3600

        for _, row in proj.iterrows():
            projecoes_completas.append({
                "EstaÃ§Ã£o": estacao,
                "MÃªs": row["mes_ano"].strftime("%Y-%m"),
                "Embarques projetados/dia": int(row["embarques_proj"]),
                "Energia Ãºtil 50% (kWh/dia)": round(row["embarques_proj"] * 0.5 * wh_por_trav / 1000, 4),
            })

        resultados.append({"EstaÃ§Ã£o": estacao, **metricas})

    df_metricas = pd.DataFrame(resultados)
    df_proj = pd.DataFrame(projecoes_completas)

    os.makedirs(RELATORIOS, exist_ok=True)
    df_metricas.to_csv(os.path.join(RELATORIOS, "metricas_modelo.csv"), index=False, encoding="utf-8-sig")
    df_proj.to_csv(os.path.join(RELATORIOS, "projecoes_12meses.csv"), index=False, encoding="utf-8-sig")

    print("\n[MÃ©tricas dos modelos]")
    print(df_metricas.to_string(index=False))
    print("\n[OK] AnÃ¡lise preditiva concluÃ­da.")

    return df_metricas, df_proj


if __name__ == "__main__":
    executar_preditiva()

