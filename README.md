# Geração Elétrica por Passagem de Pedestres no Metrô de Salvador

Trabalho A3 — Análise de Dados e Big Data, UNIFACS 2026.
Dimensionamento de um piso cinético de 100 m nas estações Acesso Norte, Pirajá e Pernambués, a partir dos embarques diários de jan/2023 a mar/2026.

## Execução

```
pip install pandas numpy matplotlib scikit-learn pyarrow
python gerar_relatorio.py
```

O arquivo `dataverse_files/emb_diarios.csv` deve estar na pasta-pai.

## Pipeline

| Etapa | Script | Saída |
|---|---|---|
| ETL | etl.py | dados/*.parquet |
| Análise descritiva | analise_descritiva.py | relatorios/*.csv |
| Visualizações | visualizacoes.py | graficos/*.png |
| Análise preditiva | analise_preditiva.py | relatorios/metricas_modelo.csv, projecoes_12meses.csv |
| Dashboard | dashboard.py | graficos/00_painel_executivo.png |
| LGPD e arquitetura | lgpd_arquitetura.py | relatorios/lgpd_e_arquitetura.txt |

## Resultados (jan–mar 2026)

**Embarques médios/dia:** Acesso Norte 25.607 · Pirajá 22.147 · Pernambués 14.090

**Energia útil em piso de 100 m, 50% de travessias:** Acesso Norte 1,067 kWh/dia · Pirajá 0,923 · Pernambués 0,587

**Ligação Pernambués–Salvador Shopping (15.000 travessias/dia, 100 m):** 1,250 kWh/dia úteis — acima do consumo de 5 lâmpadas LED de 10 W ligadas 19 h/dia.

## Parâmetros adotados

Passo de 0,75 m · 3 J por acionamento (Pavegen) · rendimento elétrico de 75%.

## Fontes

Embarques: Observatório Nacional de Mobilidade Sustentável (Insper/Motiva, 2026, v4.1). Referências: BNDES (diagnóstico RMS, tab. 54), CTB/Bahia (2021), Pavegen, Sumitomo Mitsui SAFE n. 73 (2008).

## LGPD

Os dados são agregados por estação e dia, sem qualquer informação individual. Riscos e mitigações estão descritos em relatorios/lgpd_e_arquitetura.txt.
