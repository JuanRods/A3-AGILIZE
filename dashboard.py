import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.ticker as mticker
import matplotlib.patches as mpatches
import os

DADOS = os.path.join(os.path.dirname(__file__), "dados", "metro_limpo.parquet")
GRAFICOS = os.path.join(os.path.dirname(__file__), "graficos")
ESTACOES_FOCO = ["Acesso Norte", "PirajÃ¡", "PernambuÃ©s"]
CORES = {"Acesso Norte": "#1f77b4", "PirajÃ¡": "#ff7f0e", "PernambuÃ©s": "#2ca02c"}

BNDES = {"Acesso Norte": 30711, "PirajÃ¡": 39733, "PernambuÃ©s": 15739}


def carregar() -> pd.DataFrame:
    return pd.read_parquet(DADOS)


def painel_executivo():
    df = carregar()

    passo_m = 0.75
    energia_j = 3.0
    rendimento = 0.75
    passos_100m = 100.0 / passo_m
    wh_por_trav = (passos_100m * energia_j * rendimento) / 3600

    fig = plt.figure(figsize=(18, 12))
    fig.patch.set_facecolor("#f8f9fa")

    gs = gridspec.GridSpec(3, 3, figure=fig, hspace=0.45, wspace=0.35)

    fig.text(0.5, 0.97,
             "Potencial de GeraÃ§Ã£o ElÃ©trica â€” MetrÃ´ de Salvador",
             ha="center", va="top", fontsize=16, fontweight="bold", color="#2c3e50")
    fig.text(0.5, 0.945,
             "Embarques diÃ¡rios (jan/2023â€“mar/2026) Â· Piso piezoelÃ©trico 100 m Â· Î·=75%",
             ha="center", va="top", fontsize=10, color="#555555")

    ax_serie = fig.add_subplot(gs[0, :2])
    foco = df[df["station_name"].isin(ESTACOES_FOCO)].copy()
    foco["mes_ano"] = foco["data"].dt.to_period("M").dt.to_timestamp()
    mensal = foco.groupby(["mes_ano", "station_name"])["embarques"].mean().reset_index()
    for estacao in ESTACOES_FOCO:
        d = mensal[mensal["station_name"] == estacao]
        ax_serie.plot(d["mes_ano"], d["embarques"],
                      label=estacao, color=CORES[estacao], linewidth=1.8)
    ax_serie.set_title("SÃ©rie histÃ³rica â€” mÃ©dia mensal de embarques/dia", fontsize=11, pad=8)
    ax_serie.set_ylabel("Embarques/dia", fontsize=9)
    ax_serie.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))
    ax_serie.legend(frameon=False, fontsize=8)
    ax_serie.grid(axis="y", linestyle="--", alpha=0.35)
    ax_serie.spines["top"].set_visible(False)
    ax_serie.spines["right"].set_visible(False)
    ax_serie.set_facecolor("#f8f9fa")

    ax_kpi = fig.add_subplot(gs[0, 2])
    ax_kpi.set_facecolor("#f8f9fa")
    ax_kpi.axis("off")
    per_2026 = df[(df["ano"] == 2026) & (df["mes"].isin([1, 2, 3]))]
    kpis = []
    for est in ESTACOES_FOCO:
        m = per_2026[per_2026["station_name"] == est]["embarques"].mean()
        kwh = m * 0.5 * wh_por_trav / 1000
        kpis.append((est, int(m), round(kwh, 3)))

    ax_kpi.text(0.5, 0.95, "KPIs â€” Janâ€“Mar 2026", ha="center", fontsize=10,
                fontweight="bold", transform=ax_kpi.transAxes, color="#2c3e50")
    for i, (est, media, kwh) in enumerate(kpis):
        y = 0.72 - i * 0.26
        ax_kpi.text(0.5, y, est, ha="center", fontsize=9, transform=ax_kpi.transAxes,
                    color=CORES[est], fontweight="bold")
        ax_kpi.text(0.5, y - 0.08, f"{media:,} emb/dia".replace(",", "."),
                    ha="center", fontsize=10, transform=ax_kpi.transAxes, color="#2c3e50")
        ax_kpi.text(0.5, y - 0.15, f"{kwh:.3f} kWh/dia (50%)",
                    ha="center", fontsize=8, transform=ax_kpi.transAxes, color="#555555")

    ax_bar = fig.add_subplot(gs[1, :2])
    x = np.arange(len(ESTACOES_FOCO))
    largura = 0.28
    fracs = [(0.25, "25%", "#aec7e8"), (0.50, "50%", "#6baed6"), (1.00, "100%", "#2171b5")]
    per = df[(df["ano"] == 2026) & (df["mes"].isin([1, 2, 3]))]
    medias_26 = per[per["station_name"].isin(ESTACOES_FOCO)].groupby("station_name")["embarques"].mean()
    for i, (frac, label, cor) in enumerate(fracs):
        vals = [medias_26.get(e, 0) * frac * wh_por_trav / 1000 for e in ESTACOES_FOCO]
        bars = ax_bar.bar(x + (i - 1) * largura, vals, largura, label=label, color=cor, zorder=2)
        for j, v in enumerate(vals):
            ax_bar.text(x[j] + (i - 1) * largura, v + 0.004,
                        f"{v:.3f}", ha="center", va="bottom", fontsize=7.5)
    ax_bar.set_xticks(x)
    ax_bar.set_xticklabels(ESTACOES_FOCO, fontsize=10)
    ax_bar.set_ylabel("kWh/dia", fontsize=9)
    ax_bar.set_title("Energia Ãºtil por estaÃ§Ã£o â€” cenÃ¡rios de travessia (100 m)", fontsize=11, pad=8)
    ax_bar.legend(title="Travessias", frameon=False, fontsize=8)
    ax_bar.grid(axis="y", linestyle="--", alpha=0.35)
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.set_facecolor("#f8f9fa")

    ax_pern = fig.add_subplot(gs[1, 2])
    extensoes = [25, 50, 100]
    util_vals = []
    bruto_vals = []
    for ext in extensoes:
        ps = ext / passo_m
        b = 15000 * ps * energia_j / 3_600_000
        util_vals.append(b * rendimento)
        bruto_vals.append(b)
    xp = np.arange(3)
    ax_pern.barh(xp + 0.2, bruto_vals, 0.35, label="Bruta", color="#aec7e8", zorder=2)
    ax_pern.barh(xp - 0.2, util_vals, 0.35, label="Ãštil", color="#1f77b4", zorder=2)
    ax_pern.axvline(0.95, color="red", linestyle="--", linewidth=1.2, label="Ref. 5Ã—10W (19h)")
    ax_pern.set_yticks(xp)
    ax_pern.set_yticklabels([f"{e} m" for e in extensoes])
    ax_pern.set_xlabel("kWh/dia", fontsize=9)
    ax_pern.set_title("PernambuÃ©sâ€“Shopping\n(15.000 trav./dia)", fontsize=10, pad=8)
    ax_pern.legend(frameon=False, fontsize=7)
    ax_pern.grid(axis="x", linestyle="--", alpha=0.35)
    ax_pern.spines["top"].set_visible(False)
    ax_pern.spines["right"].set_visible(False)
    ax_pern.set_facecolor("#f8f9fa")

    ax_sem = fig.add_subplot(gs[2, :2])
    dias = ["Seg", "Ter", "Qua", "Qui", "Sex", "SÃ¡b", "Dom"]
    nomes_en = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    foco_all = df[df["station_name"].isin(ESTACOES_FOCO)].copy()
    for i, (dia_pt, dia_en) in enumerate(zip(dias, nomes_en)):
        for estacao in ESTACOES_FOCO:
            vals = foco_all[
                (foco_all["station_name"] == estacao) &
                (foco_all["dia_semana_nome"] == dia_en)
            ]["embarques"]
            ax_sem.scatter([i] * len(vals), vals, alpha=0.03, color=CORES[estacao], s=5)
        medias_dia = [
            foco_all[
                (foco_all["station_name"] == est) &
                (foco_all["dia_semana_nome"] == dia_en)
            ]["embarques"].mean()
            for est in ESTACOES_FOCO
        ]
        for j, (est, med) in enumerate(zip(ESTACOES_FOCO, medias_dia)):
            ax_sem.scatter(i + (j - 1) * 0.08, med, color=CORES[est],
                           s=60, zorder=5, edgecolors="white", linewidth=0.8)

    patches = [mpatches.Patch(color=CORES[e], label=e) for e in ESTACOES_FOCO]
    ax_sem.legend(handles=patches, frameon=False, fontsize=8)
    ax_sem.set_xticks(range(7))
    ax_sem.set_xticklabels(dias, fontsize=10)
    ax_sem.set_ylabel("Embarques/dia", fontsize=9)
    ax_sem.set_title("Perfil semanal â€” mÃ©dia por dia da semana", fontsize=11, pad=8)
    ax_sem.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{x:,.0f}".replace(",", ".")))
    ax_sem.grid(axis="y", linestyle="--", alpha=0.35)
    ax_sem.spines["top"].set_visible(False)
    ax_sem.spines["right"].set_visible(False)
    ax_sem.set_facecolor("#f8f9fa")

    ax_txt = fig.add_subplot(gs[2, 2])
    ax_txt.set_facecolor("#eaf0fb")
    ax_txt.axis("off")
    narrativa = (
        "Data Storytelling\n\n"
        "Acesso Norte lidera embarques em 2025â€“26,\n"
        "com ~25.600 passageiros/dia no 1Âº tri de 2026.\n\n"
        "Um piso de 100 m nessa passarela geraria\n"
        "atÃ© 2,13 kWh/dia â€” suficientes para manter\n"
        "acesa a iluminaÃ§Ã£o de emergÃªncia de toda\n"
        "a estaÃ§Ã£o por uma noite.\n\n"
        "Na ligaÃ§Ã£o PernambuÃ©sâ€“Salvador Shopping,\n"
        "as 15.000 travessias/dia projetadas pela CTB\n"
        "resultariam em 1,25 kWh Ãºteis sobre 100 m â€”\n"
        "superando o consumo de 5 lÃ¢mpadas LED\n"
        "de 10 W ligadas por 19 horas.\n\n"
        "A sazonalidade Ã© baixa; picos ocorrem\n"
        "nos dias Ãºteis. Fins de semana caem ~35%."
    )
    ax_txt.text(0.08, 0.95, narrativa, transform=ax_txt.transAxes,
                fontsize=8.5, va="top", color="#2c3e50", linespacing=1.5)

    os.makedirs(GRAFICOS, exist_ok=True)
    saida = os.path.join(GRAFICOS, "painel_executivo.png")
    fig.savefig(saida, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"  Painel executivo salvo: {saida}")


if __name__ == "__main__":
    painel_executivo()

