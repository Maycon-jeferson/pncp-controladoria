# PNCP Controladoria

Projeto de ETL e análise das contratações públicas federais do PNCP publicadas em 2025.

## Estrutura

- `data/raw/`: CSVs oficiais recebidos no kit do projeto.
- `data/processed/`: arquivos gerados pelo pipeline.
- `src/`: scripts Python originais do kit do mentor.
- `sql/`: criação do banco e consultas de negócio.
- `powerbi/`: arquivo do relatório Power BI.
- `docs/`: materiais complementares do projeto.

## Tecnologias

Python 3.10+, Pandas, PostgreSQL, psycopg2, SQL e Power BI Desktop.

## Configuração

1. Crie um ambiente virtual e instale as dependências com `pip install -r requirements.txt`.
2. Copie `.env.example` para `.env` e informe as credenciais locais do PostgreSQL.
3. Não versione o arquivo `.env` nem credenciais reais.

O pipeline e as consultas serão completados nas próximas etapas.
