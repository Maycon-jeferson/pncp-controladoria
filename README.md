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

Python 3.10 ou superior, Pandas, PostgreSQL, psycopg2, SQL e Power BI Desktop.

## Preparar o ambiente Python

No PowerShell, na pasta do projeto:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Para confirmar Python, Pandas e o driver PostgreSQL:

```powershell
python --version
python -c "import pandas, psycopg2; print('pandas', pandas.__version__); print('psycopg2', psycopg2.__version__)"
```

## Configurar e testar PostgreSQL

Instale/inicie o PostgreSQL local, crie o banco `pncp_controladoria`, copie `.env.example` para `.env` e configure as credenciais locais. Depois, com o ambiente virtual ativo, teste a conexão:

```powershell
python -c "from src import banco; c = banco.conectar(); print('Conexão PostgreSQL OK; versão:', c.server_version); c.close()"
```

O teste precisa de um servidor PostgreSQL ativo na configuração indicada pelo `.env`. Não versione `.env` nem credenciais reais.

## Andamento

O ambiente Python e as dependências foram preparados. O pipeline e as consultas serão completados nas próximas etapas.

## Auditoria inicial

Os achados, contagens e decisões de tratamento dos arquivos brutos estão em [docs/auditoria_inicial.md](docs/auditoria_inicial.md).
