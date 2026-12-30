# PNCP Controladoria

Projeto de ETL e análise das contratações públicas federais do PNCP publicadas em 2025.

## Estrutura

- `data/raw/`: camada Bronze, com os CSVs oficiais preservados como recebidos.
- `data/processed/silver/`: tabelas de origem limpas, antes de joins e regras finais.
- `data/processed/gold/`: fato, dimensões e resumo de rejeições prontos para análise.
- `src/`: scripts Python originais do kit do mentor.
- `sql/`: criação do banco e consultas de negócio.
- `powerbi/`: arquivo do relatório Power BI.
- `docs/`: materiais complementares do projeto.
- `notebooks/`: cadernos de execução Bronze → Silver e Silver → Gold.

> **Nota:** Rode primeiro o notebook Bronze → Silver e depois o Silver → Gold. Bronze permanece intacta; Silver e Gold são geradas localmente e podem ser recriadas.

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

## Modelo dimensional e carga PostgreSQL

Crie uma vez o banco `pncp_controladoria` no pgAdmin ou equivalente. O DDL [`sql/01_criar_banco.sql`](sql/01_criar_banco.sql) cria primeiro as quatro dimensões e depois a fato, com PKs, FKs, chaves únicas e restrições. O diagrama e o grão estão em [docs/modelo_estelar.md](docs/modelo_estelar.md).

Com o ambiente virtual ativo e `.env` configurado, execute:

```powershell
python -m src.carregar
```

O comando gera Silver e Gold, aplica o DDL e faz Full Load em uma transação: limpa os dados existentes, carrega dimensões antes da fato e confere as contagens. Em caso de erro, a transação é revertida.

## Andamento

O ambiente Python e as dependências estão preparados. O pipeline mantém Bronze em `data/raw/` e gera as camadas Silver e Gold em `data/processed/`.

## Executar a limpeza e transformação

Com o ambiente virtual ativo:

```powershell
python -m src.limpeza
python -m src.montar_tabelas
```

O primeiro comando executa os casos de exemplo das funções de limpeza. Para executar o ETL em etapas, abra e rode primeiro todas as células de [05_bronze_para_silver.ipynb](notebooks/05_bronze_para_silver.ipynb), depois as de [06_silver_para_gold.ipynb](notebooks/06_silver_para_gold.ipynb). O primeiro notebook gera as tabelas limpas em `data/processed/silver/`; o segundo lê Silver e gera fato, dimensões e rejeições em `data/processed/gold/`. As camadas são regeneráveis e ficam fora do Git.

Como atalho, `python -m src.montar_tabelas` também executa as duas etapas em sequência. As decisões e contagens de rejeição estão em [docs/transformacoes_etapa_05.md](docs/transformacoes_etapa_05.md).

## Auditoria inicial

Os achados, contagens e decisões de tratamento dos arquivos brutos estão em [docs/auditoria_inicial.md](docs/auditoria_inicial.md).
