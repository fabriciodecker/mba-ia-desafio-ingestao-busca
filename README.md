# Ingestão e Busca Semântica com LangChain e Postgres

## Objetivo

Você deve entregar um software capaz de:

- Ingestão: Ler um arquivo PDF e salvar suas informações em um banco de dados PostgreSQL com extensão pgVector.
- Busca: Permitir que o usuário faça perguntas via linha de comando (CLI) e receba respostas baseadas apenas no conteúdo do PDF.

## Exemplo no CLI

Faça sua pergunta:

```
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento foi de 10 milhões de reais.

---

Perguntas fora do contexto:

PERGUNTA: Quantos clientes temos em 2024?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

## Tecnologias obrigatórias

- Linguagem: Python
- Framework: LangChain
- Banco de dados: PostgreSQL + pgVector
- Execução do banco de dados: Docker & Docker Compose (docker-compose fornecido no repositório de exemplo)

## Pacotes recomendados

- Split: `from langchain_text_splitters import RecursiveCharacterTextSplitter`
- Embeddings (OpenAI): `from langchain_openai import OpenAIEmbeddings`
- Embeddings (Gemini): `from langchain_google_genai import GoogleGenerativeAIEmbeddings`
- PDF: `from langchain_community.document_loaders import PyPDFLoader`
- Ingestão: `from langchain_postgres import PGVector`
- Busca: `similarity_search_with_score(query, k=10)`

## OpenAI

- Crie uma API Key da OpenAI.
- Você vai precisar de um modelo de embeddings e de um modelo de LLM para responder. Consulte a documentação oficial da OpenAI para ver os modelos disponíveis.

## Gemini

- Crie uma API Key da Google.
- Você vai precisar de um modelo de embeddings e de um modelo de LLM para responder. Consulte a documentação oficial do Google para ver os modelos disponíveis.

Os limites de requisições gratuitas dos modelos podem mudar com frequência. Para informações atualizadas, consulte a documentação oficial do Google.

## Escolha dos modelos

Este desafio não fixa modelos. Nomes e versões mudam com frequência e alguns são descontinuados, então faz parte do desafio consultar a documentação oficial do provedor que você escolher, ver quais modelos estão disponíveis no momento e selecionar os que atendem ao objetivo. Para o volume deste desafio, os modelos mais leves e baratos de cada provedor são suficientes.

Atenção: modelos de embedding diferentes geram vetores com dimensões diferentes. A tabela de vetores é criada na primeira ingestão, já com a dimensão do modelo que você escolheu. Se você trocar de modelo de embeddings depois disso, a ingestão passa a falhar por incompatibilidade de dimensão. Nesse caso é responsabilidade sua apagar a collection existente (ou o volume do banco) e refazer a ingestão do zero com o novo modelo.

## Requisitos

### 1. Ingestão do PDF

- O PDF deve ser dividido em chunks de 1000 caracteres com overlap de 150.
- Cada chunk deve ser convertido em embedding.
- Os vetores devem ser armazenados no banco de dados PostgreSQL com pgVector.

### 2. Consulta via CLI

Criar um script Python para simular um chat no terminal.

Passos ao receber uma pergunta:

- Vetorizar a pergunta.
- Buscar os 10 resultados mais relevantes (k=10) no banco vetorial.
- Montar o prompt e chamar a LLM.
- Retornar a resposta ao usuário.

Prompt a ser utilizado:

```
CONTEXTO:
{resultados concatenados do banco de dados}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta do usuário}

RESPONDA A "PERGUNTA DO USUÁRIO"
```

## Estrutura obrigatória do projeto

Faça um fork do repositório para utilizar a estrutura abaixo: https://github.com/devfullcycle/mba-ia-desafio-ingestao-busca

```
├── docker-compose.yml
├── requirements.txt      # Dependências
├── .env.example          # Template das variáveis de ambiente
├── src/
│   ├── ingest.py         # Script de ingestão do PDF
│   ├── search.py         # Script de busca
│   ├── chat.py           # CLI para interação com usuário
├── document.pdf          # PDF para ingestão
└── README.md             # Instruções de execução
```

## VirtualEnv para Python

Crie e ative um ambiente virtual antes de instalar dependências:

```
python3 -m venv venv
source venv/bin/activate
```

## Configuração

Crie o ambiente virtual e instale as dependências:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Copie o arquivo de exemplo e informe pelo menos uma chave de API:

```bash
cp .env.example .env
```

As opções disponíveis são:

- `AI_PROVIDER=openai` com `OPENAI_API_KEY`
- `AI_PROVIDER=gemini` com `GOOGLE_API_KEY`

Configure também `PDF_PATH`, `DATABASE_URL` e `PG_VECTOR_COLLECTION_NAME`.
O projeto usa por padrão `input/document.pdf`.

Os parâmetros de processamento podem ser ajustados no `.env`:

- `CHUNK_SIZE=1000`
- `CHUNK_OVERLAP=150`
- `SEARCH_K=10`

## Ordem de execução

1. Subir o banco de dados:

```bash
docker compose up -d
```

2. Executar a ingestão do PDF diretamente:

```bash
python src/ingest.py
```

3. Iniciar o menu interativo:

```bash
python src/chat.py
```

O menu permite:

- Escolher o provedor OpenAI ou Google Gemini para a sessão.
- Ingerir o PDF configurado em `PDF_PATH`.
- Informar o caminho de um novo PDF para ingestão.
- Fazer perguntas em uma sessão de chat.
- Encerrar o programa.

Na sessão de perguntas, use `PERGUNTA:` e digite `sair`, `exit` ou `quit` para voltar ao menu.
A escolha do provedor vale enquanto o programa estiver aberto e não altera o `.env`.
Configure no `.env` a chave e os modelos do provedor que pretende usar. Se mudar de
provedor de embeddings, faça a ingestão novamente antes de consultar, para que os
vetores da collection correspondam ao provedor selecionado.

## Uso de tokens

Após cada pergunta, o CLI exibe os tokens de entrada e saída da LLM quando o provedor
retorna esses metadados, além de uma estimativa dos tokens usados para o embedding da
pergunta. Na ingestão, exibe uma estimativa do total de tokens de embedding dos chunks.
As estimativas são calculadas com `tiktoken` e podem diferir da contagem e cobrança
reais, especialmente para modelos Gemini. Os valores da LLM são os reportados pelo
provedor; consulte o painel do provedor para conferir o uso faturado.

## Troca de modelo de embeddings

Modelos de embeddings podem produzir vetores com dimensões diferentes. Ao trocar `OPENAI_EMBEDDING_MODEL` ou `GOOGLE_EMBEDDING_MODEL`, configure `PRE_DELETE_COLLECTION=true` ou recrie o volume PostgreSQL antes de ingerir novamente:

```bash
docker compose down -v
docker compose up -d
python src/ingest.py
```