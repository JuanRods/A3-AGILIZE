import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import os

DADOS = os.path.join(os.path.dirname(__file__), "dados", "metro_limpo.parquet")
GRAFICOS = os.path.join(os.path.dirname(__file__), "graficos")
ESTACOES_FOCO = ["Acesso Norte", "PirajÃ¡", "PernambuÃ©s"]

CORES = {
    "Acesso Norte": "#1f77b4",
    "PirajÃ¡": "#ff7f0e",
    "PernambuÃ©s": "#2ca02c",
}

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 150,
})


def carregar(caminho: str) -> pd.DataFrame:
    return pd.read_parquet(caminho)


def fig_serie_temporal(df: pd.DataFrame):
    foco = df[df["station_name"].isin(ESTACOES_FOCO)].copy()
    foco["mes_ano"] = foco["data"].dt.to_period("M").dt.to_timestamp()
    mensal = (
        foco.groupby(["mes_ano", "station_name"])["embarques"]
        .mean()
        .reset_index()
    )

    fig, ax = plt.subplots(figsize=(12, 5))
    for estacao in ESTACOES_FOCO:
        dados = mensal[mensal["station_name"] == estacao]
        ax.plot(dados["mes_ano"], dados["embarques"],
                label=estacao, color=CORES[estacao], linewidth=1.8)

    ax.set_title("MÃ©dia diÃ¡ria de embarques por mÃªs â€” jan/2023 a mar/2026",
                 fontsize=12, pad=12)
    ax.set_xlabel("MÃªs", fontsize=10)
    ax.set_ylabel("Embarques mÃ©dios/dia", fontsize=10)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))
    ax.legend(frameon=False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    _salvar(fig, "serie_temporal.png")


def fig_comparativo_estacoes(df: pd.DataFrame):
    foco = df[df["station_name"].isin(ESTACOES_FOCO)]
    periodos = {
        "2025": foco[foco["ano"] == 2025],
        "Janâ€“Mar\n2026": foco[(foco["ano"] == 2026) & (foco["mes"].isin([1, 2, 3]))],
    }

    x = np.arange(len(ESTACOES_FOCO))
    largura = 0.35
    fig, ax = plt.subplots(figsize=(9, 5))

    bndes = [30711, 39733, 15739]
    ax.bar(x - largura, bndes, largura, label="Maio/2023 (BNDES)", color="#aec7e8", zorder=2)

    for i, (label, subset) in enumerate(periodos.items()):
        medias = [
            subset[subset["station_name"] == e]["embarques"].mean()
            for e in ESTACOES_FOCO
        ]
        offset = (i - 0.5) * largura + largura
        ax.bar(x + offset * 0.5, medias, largura * 0.9,
               label=label,
               color=[CORES[e] for e in ESTACOES_FOCO],
               alpha=0.85, zorder=2)

    ax.set_xticks(x)
    ax.set_xticklabels(ESTACOES_FOCO, fontsize=10)
    ax.set_ylabel("Embarques mÃ©dios/dia", fontsize=10)
    ax.set_title("Comparativo de mÃ©dias por estaÃ§Ã£o e perÃ­odo", fontsize=12, pad=12)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))
    ax.legend(frameon=False, fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    _salvar(fig, "comparativo_estacoes.png")


def fig_energia_cenarios(df: pd.DataFrame):
    passo_m = 0.75
    energia_j = 3.0
    rendimento = 0.75
    extensao_m = 100.0
    passos = extensao_m / passo_m
    wh_por_travessia = (passos * energia_j * rendimento) / 3600

    periodo = df[(df["ano"] == 2026) & (df["mes"].isin([1, 2, 3]))]
    foco = periodo[periodo["station_name"].isin(ESTACOES_FOCO)]
    medias = foco.groupby("station_name")["embarques"].mean()

    fracs = [0.25, 0.50, 1.00]
    labels_frac = ["25%", "50%", "100%"]
    x = np.arange(len(ESTACOES_FOCO))
    largura = 0.25

    fig, ax = plt.subplots(figsize=(9, 5))
    for i, (frac, label) in enumerate(zip(fracs, labels_frac)):
        valores = [
            medias.get(e, 0) * frac * wh_por_travessia / 1000
            for e in ESTACOES_FOCO
        ]
        ax.bar(x + (i - 1) * largura, valores, largura,
               label=f"Travessias: {label}", zorder=2)
        for j, v in enumerate(valores):
            ax.text(x[j] + (i - 1) * largura, v + 0.005,
                    f"{v:.3f}", ha="center", va="bottom", fontsize=8)

    ax.set_xticks(x)
    ax.set_xticklabels(ESTACOES_FOCO, fontsize=10)
    ax.set_ylabel("Energia Ãºtil (kWh/dia)", fontsize=10)
    ax.set_title("Energia Ãºtil estimada por estaÃ§Ã£o â€” piso de 100 m (janâ€“mar 2026)",
                 fontsize=11, pad=12)
    ax.legend(frameon=False, fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    _salvar(fig, "energia_cenarios.png")


def fig_dimensionamento_pernambues():
    travessias = 15000
    passo_m = 0.75
    energia_j = 3.0
    rendimento = 0.75

    extensoes = [25, 50, 100]
    util = []
    bruto = []
    for ext in extensoes:
        passos = ext / passo_m
        b = travessias * passos * energia_j / 3_600_000
        u = b * rendimento
        bruto.append(b)
        util.append(u)

    x = np.arange(len(extensoes))
    largura = 0.4
    fig, ax = plt.subplots(figsize=(8, 5))
    bars_b = ax.bar(x - largura / 2, bruto, largura, label="Energia bruta", color="#aec7e8", zorder=2)
    bars_u = ax.bar(x + largura / 2, util, largura, label="Energia Ãºtil (Î·=75%)", color="#1f77b4", zorder=2)

    for bar in list(bars_b) + list(bars_u):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.01,
                f"{h:.3f}", ha="center", va="bottom", fontsize=9)

    ax.axhline(0.95, color="red", linestyle="--", linewidth=1.2,
               label="Ref.: 5 lÃ¢mpadas 10W (19h)")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{e} m" for e in extensoes], fontsize=11)
    ax.set_ylabel("kWh/dia", fontsize=10)
    ax.set_title("Dimensionamento â€” PernambuÃ©sâ€“Salvador Shopping\n(15.000 travessias/dia, piso Pavegen)", fontsize=11, pad=12)
    ax.legend(frameon=False, fontsize=9)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    _salvar(fig, "dimensionamento_pernambues.png")


def fig_boxplot_semanal(df: pd.DataFrame):
    foco = df[df["station_name"].isin(ESTACOES_FOCO)].copy()
    ordem = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    nomes_pt = ["Seg", "Ter", "Qua", "Qui", "Sex", "SÃ¡b", "Dom"]

    fig, axes = plt.subplots(1, 3, figsize=(14, 5), sharey=False)
    for ax, estacao in zip(axes, ESTACOES_FOCO):
        dados_est = foco[foco["station_name"] == estacao]
        grupos = [dados_est[dados_est["dia_semana_nome"] == d]["embarques"].values for d in ordem]
        bp = ax.boxplot(grupos, patch_artist=True, medianprops={"color": "white", "linewidth": 2})
        for patch in bp["boxes"]:
            patch.set_facecolor(CORES[estacao])
            patch.set_alpha(0.75)
        ax.set_xticklabels(nomes_pt, fontsize=9)
        ax.set_title(estacao, fontsize=11)
        ax.set_ylabel("Embarques/dia" if estacao == ESTACOES_FOCO[0] else "", fontsize=9)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))
        ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle("DistribuiÃ§Ã£o de embarques por dia da semana (jan/2023â€“mar/2026)",
                 fontsize=12, y=1.01)
    plt.tight_layout()
    _salvar(fig, "boxplot_semanal.png")


def fig_mapa_calor_mensal(df: pd.DataFrame):
    foco = df[df["station_name"].isin(ESTACOES_FOCO)].copy()

    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    meses_pt = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
                "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

    for ax, estacao in zip(axes, ESTACOES_FOCO):
        dados_est = foco[foco["station_name"] == estacao]
        pivot = (
            dados_est.groupby(["ano", "mes"])["embarques"]
            .mean()
            .unstack(level="mes")
        )
        pivot.columns = [meses_pt[c - 1] for c in pivot.columns]

        im = ax.imshow(pivot.values, aspect="auto", cmap="YlOrRd")
        ax.set_xticks(range(len(pivot.columns)))
        ax.set_xticklabels(pivot.columns, fontsize=8)
        ax.set_yticks(range(len(pivot.index)))
        ax.set_yticklabels(pivot.index, fontsize=9)
        ax.set_title(estacao, fontsize=11)
        plt.colorbar(im, ax=ax, format="%,.0f", shrink=0.85)

    fig.suptitle("Mapa de calor â€” mÃ©dia diÃ¡ria de embarques por mÃªs e ano",
                 fontsize=12, y=1.02)
    plt.tight_layout()
    _salvar(fig, "mapa_calor_mensal.png")


def fig_projecao_energia_anual(df: pd.DataFrame):
    passo_m = 0.75
    energia_j = 3.0
    rendimento = 0.75
    extensao_m = 100.0
    passos = extensao_m / passo_m
    wh_por_travessia = (passos * energia_j * rendimento) / 3600

    foco = df[df["station_name"].isin(ESTACOES_FOCO)].copy()
    foco["mes_ano"] = foco["data"].dt.to_period("M").dt.to_timestamp()

    mensal = (
        foco.groupby(["mes_ano", "station_name"])["embarques"]
        .mean()
        .reset_index()
    )
    mensal["kwh_50pct"] = mensal["embarques"] * 0.5 * wh_por_travessia / 1000

    fig, ax = plt.subplots(figsize=(12, 5))
    for estacao in ESTACOES_FOCO:
        dados = mensal[mensal["station_name"] == estacao]
        ax.plot(dados["mes_ano"], dados["kwh_50pct"],
                label=estacao, color=CORES[estacao], linewidth=1.8, marker="o", markersize=3)

    ax.set_title("Energia Ãºtil estimada/dia â€” 50% de travessias, piso 100 m",
                 fontsize=12, pad=12)
    ax.set_xlabel("MÃªs", fontsize=10)
    ax.set_ylabel("kWh/dia", fontsize=10)
    ax.legend(frameon=False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout()
    _salvar(fig, "energia_mensal_estimada.png")


def _salvar(fig, nome: str):
    os.makedirs(GRAFICOS, exist_ok=True)
    caminho = os.path.join(GRAFICOS, nome)
    fig.savefig(caminho, bbox_inches="tight")
    plt.close(fig)
    print(f"  GrÃ¡fico salvo: {caminho}")


def executar_visualizacoes():
    print("=" * 60)
    print("VisualizaÃ§Ãµes â€” MetrÃ´ de Salvador")
    print("=" * 60)
    df = carregar(DADOS)

    print("\nGerando grÃ¡ficos...")
    fig_serie_temporal(df)
    fig_comparativo_estacoes(df)
    fig_energia_cenarios(df)
    fig_dimensionamento_pernambues()
    fig_boxplot_semanal(df)
    fig_mapa_calor_mensal(df)
    fig_projecao_energia_anual(df)

    print("\n[OK] Todos os grÃ¡ficos gerados em /graficos/")


if __name__ == "__main__":
    executar_visualizacoes()

