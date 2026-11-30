import os

RELATORIOS = os.path.join(os.path.dirname(__file__), "relatorios")

DOCUMENTO_LGPD = """
================================================================================
CONFORMIDADE LGPD E ARQUITETURA DE DADOS
Trabalho A3 — Análise de Dados e Big Data
Potencial de Geração Elétrica — Metrô de Salvador
================================================================================

1. ARQUITETURA DE DADOS CONCEITUAL
────────────────────────────────────────────────────────────────────────────────

A solução adota uma arquitetura em duas camadas complementares:

DATA LAKE (camada bruta)
  Armazena os dados em seu formato original, sem transformações, garantindo
  rastreabilidade e possibilidade de reprocessamento.

  Fontes ingeridas:
  • emb_diarios.csv / .parquet — série histórica de embarques por estação
  • Dados BNDES (tab. 54) — referência de dias úteis típicos, maio/2023
  • Previsão CTB/Bahia 2021 — fluxo estimado Pernambués–Salvador Shopping
  • Referência técnica Pavegen — rendimento por passo (3 J)
  • Referência experimental Tóquio — 0,94 J por passagem (Yaesu, 2008)

  Formato de armazenamento: Parquet colunar (compressão Snappy)
  Particionamento: por ano e unidade de negócio

DATA WAREHOUSE (camada analítica)
  Armazena dados tratados, agregados e enriquecidos para consumo
  por dashboards e modelos.

  Tabelas fato:
  • fato_embarques_diarios       — granularidade: estação × dia
  • fato_energia_estimada_mensal — granularidade: estação × mês × cenário

  Dimensões:
  • dim_estacao   — código, nome, linha, município, coordenadas (sem dados pessoais)
  • dim_tempo     — data, dia da semana, feriado, trimestre, ano
  • dim_cenario   — extensão ativa (m), rendimento, fração de travessias

  O separação Lake / Warehouse garante que dados brutos com eventual
  informação sensível (ex.: registros individualizados futuros) fiquem
  restritos à camada de ingestão, enquanto apenas agregações e médias
  chegam à camada de análise.


2. PROCESSO ETL — FLUXO DESCRITIVO
────────────────────────────────────────────────────────────────────────────────

EXTRAÇÃO
  ┌──────────────────────────────────────────────────────────────┐
  │  Fonte: Dataverse ONMS (Insper / Motiva)                     │
  │  Formato: CSV tabulado → Parquet                             │
  │  Protocolo: download direto via DOI (sem dados pessoais)     │
  └──────────────────────────────────────────────────────────────┘
              │
              ▼
TRANSFORMAÇÃO
  ┌──────────────────────────────────────────────────────────────┐
  │  T1. Filtro de unidade: manter apenas "Metrô Bahia"          │
  │  T2. Filtro de tipo: manter apenas "Bloqueio"                │
  │  T3. Remoção de nulos: station_name ausente → descartado     │
  │  T4. Recorte temporal: jan/2023 – mar/2026                   │
  │  T5. Validação de unicidade: par (estação, data) único       │
  │  T6. Enriquecimento: ano, mês, dia_semana, trimestre,        │
  │      flag fim_de_semana                                      │
  │  T7. Cálculo de energia: baseado em parâmetros físicos       │
  │      documentados (Pavegen, referência Tóquio)               │
  └──────────────────────────────────────────────────────────────┘
              │
              ▼
CARGA
  ┌──────────────────────────────────────────────────────────────┐
  │  Destino: /dados/metro_limpo.parquet                         │
  │  Destino full: /dados/metro_completo.parquet                 │
  │  Tabelas analíticas: /relatorios/*.csv                       │
  └──────────────────────────────────────────────────────────────┘

Critérios de qualidade aplicados no ETL:
  • Sem imputação de valores ausentes (preserva publicação original)
  • Ausências contadas mas não preenchidas, conforme metodologia do relatório
  • Divergências de distribuição (Campo da Pólvora 2023–2024) documentadas
    e excluídas da análise comparativa por estação


3. CONFORMIDADE LGPD — RISCOS E CONTROLES
────────────────────────────────────────────────────────────────────────────────

NATUREZA DOS DADOS UTILIZADOS
  Os dados do Observatório Nacional de Mobilidade Sustentável são
  AGREGADOS por estação e dia — não contêm informações individuais,
  biométricas ou de localização de pessoas identificáveis. Enquadram-se
  como dados estatísticos sem titular determinado (Art. 5º, LGPD).

RISCOS ÉTICOS IDENTIFICADOS

  Risco 1 — Inferência de comportamento individual
    Descrição: séries de alta granularidade temporal poderiam, em
    conjunto com outras bases, permitir inferências sobre padrões
    de deslocamento de grupos populacionais.
    Mitigação: o projeto opera apenas com totais diários agregados.
    Nenhuma informação de catraca individual, bilhete ou usuário
    é processada ou armazenada.

  Risco 2 — Vigilância de pedestres em cenário futuro
    Descrição: um sistema de contagem de travessias para alimentar
    o modelo preditivo de energia poderia coletar imagens ou dados
    biométricos.
    Mitigação: a contagem deverá ser feita por sensores de pressão
    ou infravermelhos que registram apenas presença/ausência, sem
    identificação. Nenhuma câmera ou dado de identidade é necessário
    para o cálculo de energia.

  Risco 3 — Uso secundário de dados operacionais
    Descrição: dados de bilhetagem contêm implicitamente padrões
    de deslocamento que poderiam ser usados para fins não declarados.
    Mitigação: o projeto não acessa dados de bilhetagem individuais.
    A base pública do ONMS já é anonimizada na fonte.

PRINCÍPIOS LGPD ATENDIDOS

  Finalidade (Art. 6º, I)
    Os dados são usados exclusivamente para dimensionar potencial
    energético de pisos cinéticos em acessos ao metrô.

  Necessidade (Art. 6º, III)
    Utiliza-se apenas o mínimo necessário: totais diários por estação.
    Nenhuma informação individual é coletada ou inferida.

  Transparência (Art. 6º, VI)
    A fonte dos dados é pública e citada. O método de estimativa é
    reproduzível e documentado.

  Segurança (Art. 6º, VII)
    Os arquivos processados são armazenados localmente com acesso
    restrito. Nenhum dado é transmitido a terceiros.

  Não discriminação (Art. 6º, IX)
    O projeto não segmenta, perfila ou trata grupos populacionais
    de forma diferenciada.

RECOMENDAÇÕES PARA EXPANSÃO DO PROJETO
  • Caso contagens presenciais sejam realizadas, utilizar sensores de
    contagem sem identificação biométrica.
  • Publicar o código e as tabelas derivadas sob licença aberta para
    permitir auditoria pública.
  • Realizar Avaliação de Impacto à Proteção de Dados (AIPD) antes de
    qualquer integração com sistemas que processem dados individuais.
================================================================================
"""


def gerar_documento():
    os.makedirs(RELATORIOS, exist_ok=True)
    caminho = os.path.join(RELATORIOS, "lgpd_e_arquitetura.txt")
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(DOCUMENTO_LGPD)
    print(f"Documento gerado: {caminho}")
    print(DOCUMENTO_LGPD)


if __name__ == "__main__":
    gerar_documento()
