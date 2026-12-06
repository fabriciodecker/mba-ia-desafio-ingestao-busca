# Roteiro de implementação

## 1. Objetivo

Implementar um sistema de geração aumentada por recuperação (RAG) em Python que:

1. Extraia texto de um PDF.
2. Divida o conteúdo em partes menores.
3. Gere embeddings e os armazene no PostgreSQL com pgVector.
4. Receba perguntas em uma CLI.
5. Recupere os trechos mais relevantes e peça a uma LLM que responda somente com esse contexto.
6. Recuse respostas quando o contexto não for suficiente.

## 2. Estado atual do projeto

A base já contém os principais componentes exigidos:

- `docker-compose.yml`: provisiona PostgreSQL com a extensão pgVector.
- `requirements.txt`: inclui LangChain, integração com PostgreSQL e provedores OpenAI/Gemini.
- `src/ingest.py`: contém o ponto de entrada da ingestão, mas ainda não processa o PDF.
- `src/search.py`: contém o template de prompt, mas ainda não executa a busca.
- `src/chat.py`: contém a CLI, mas ainda não inicia o ciclo de perguntas e respostas.
- `.env.example`: define as principais variáveis de configuração.

O PDF disponível atualmente está em `input/document.pdf`. 

## 3. Etapas de implementação

### Etapa 1 — Configuração de ambiente

Criar o ambiente virtual e instalar as dependências:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Criar `.env` a partir de `.env.example` e configurar:

- Uma chave do provedor de IA escolhido: `GOOGLE_API_KEY` ou `OPENAI_API_KEY`.
- O modelo de embedding correspondente.
- `DATABASE_URL`.
- `PG_VECTOR_COLLECTION_NAME`.
- `PDF_PATH`.

Exemplo de conexão local com PostgreSQL:

```text
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/rag
```

Não adicionar `.env` ao controle de versão.

### Etapa 2 — Subir e validar o banco

Executar:

```bash
docker compose up -d
```

Confirmar:

- O serviço `postgres` está saudável.
- A extensão `vector` foi criada.
- A porta `5432` está acessível.

O bootstrap já está preparado pelo `docker-compose.yml`. Não é necessário criar a extensão manualmente em execuções normais.

### Etapa 3 — Implementar o carregamento e divisão do PDF

Em `src/ingest.py`:

1. Carregar `PDF_PATH` com `load_dotenv`.
2. Validar se a variável existe e se o arquivo pode ser aberto.
3. Carregar o PDF com `PyPDFLoader`.
4. Dividir os documentos com `RecursiveCharacterTextSplitter`.
5. Usar obrigatoriamente:
   - `chunk_size=1000`
   - `chunk_overlap=150`

Exemplo de responsabilidades esperadas:

```python
def load_pdf(pdf_path: str):
    pass


def split_documents(documents):
    pass
```

Recomenda-se atribuir metadados úteis, como nome e número da página, para facilitar diagnósticos futuros. Isso não altera o conteúdo enviado ao modelo.

### Etapa 4 — Configurar embeddings

Escolher um provedor e implementar o cliente correspondente em `src/ingest.py`.

Opção OpenAI:

- `OpenAIEmbeddings`
- Configurar `OPENAI_API_KEY`
- Configurar `OPENAI_EMBEDDING_MODEL`

Opção Google Gemini:

- `GoogleGenerativeAIEmbeddings`
- Configurar `GOOGLE_API_KEY`
- Configurar `GOOGLE_EMBEDDING_MODEL`

Consultar a documentação do provedor no momento da implementação para selecionar modelos disponíveis. Não se deve misturar diferentes modelos de embedding na mesma collection, pois as dimensões dos vetores podem ser incompatíveis.

Se o modelo de embedding precisar ser trocado, a collection existente deverá ser removida ou o volume PostgreSQL deverá ser recriado antes de repetir a ingestão.

### Etapa 5 — Persistir os chunks no pgVector

Em `src/ingest.py`:

1. Instanciar `PGVector` com:
   - `embeddings`
   - `collection_name`
   - `connection`
   - `use_jsonb=True`, se desejado para metadados
2. Adicionar os documentos divididos ao banco.
3. Informar ao usuário quantos chunks foram carregados.
4. Finalizar com uma mensagem clara de sucesso ou um erro acionável.

Implementar uma única fonte de configuração para evitar divergências entre ingestão e busca:

- Mesma `DATABASE_URL`
- Mesma `PG_VECTOR_COLLECTION_NAME`
- Mesmo provedor e modelo de embeddings

Antes de executar novamente a ingestão, observar que ela pode criar entradas duplicadas dependendo do comportamento da implementação escolhida. Para o entregável, recomenda-se tornar a operação previsível, removendo ou recriando a collection antes da nova ingestão, conforme o fluxo do projeto.

### Etapa 6 — Implementar a recuperação semântica

Em `src/search.py`:

1. Instanciar os mesmos embeddings usados na ingestão.
2. Abrir a mesma collection configurada em `src/ingest.py`.
3. Receber a pergunta do usuário.
4. Executar `similarity_search_with_score(query, k=10)`.
5. Concatenar o conteúdo dos documentos recuperados no campo `contexto`.
6. Incluir a pergunta no template `PROMPT_TEMPLATE`.

A recuperação deve funcionar independentemente da implementação da CLI. Portanto, `search_prompt(question=None)` deve criar ou executar uma cadeia e retornar um objeto utilizável por `chat.py`.

### Etapa 7 — Configurar a LLM

Escolher o modelo de chat no mesmo provedor dos embeddings ou em um provedor diferente.

Usar um modelo leve e econômico compatível com a API disponível no momento da implementação. O requisito não fixa nome ou versão de modelo.

Montar o prompt exatamente com:

- Contexto recuperado.
- Regras de não inventar informação.
- Exemplo de recusas.
- Pergunta do usuário.

### Etapa 8 — Implementar a CLI

Em `src/chat.py`:

1. Inicializar a cadeia por meio de `search_prompt()`.
2. Informar se a inicialização falhou.
3. Exibir um prompt `PERGUNTA:` em loop.
4. Ler uma linha vazia ou comandos de saída definidos pelo projeto, como `sair`, para encerrar.
5. Enviar a pergunta à cadeia.
6. Exibir a resposta como `RESPOSTA:`.
7. Tratar erros de API, banco e configuração sem interromper a aplicação silenciosamente.

Exemplo de interação:

```text
PERGUNTA: Qual o faturamento da Empresa SuperTechIABrazil?
RESPOSTA: O faturamento foi de 10 milhões de reais.

PERGUNTA: Qual é a capital da França?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

## 4. Ordem de execução

1. Configurar o ambiente virtual e o arquivo `.env`.
2. Executar `docker compose up -d`.
3. Executar `python src/ingest.py`.
4. Executar `python src/chat.py`.
5. Testar perguntas presentes no PDF e perguntas fora do contexto.

## 5. Checklist de critérios de aceitação

### Infraestrutura

- [ ] `docker compose up -d` inicia o banco.
- [ ] PostgreSQL aceita conexões.
- [ ] A extensão `vector` está disponível.
- [ ] `.env.example` contém todas as configurações necessárias.
- [ ] `.env` não está versionado.

### Ingestão

- [ ] `PyPDFLoader` lê o PDF configurado em `PDF_PATH`.
- [ ] O texto é dividido em chunks de 1000 caracteres com overlap de 150.
- [ ] Cada chunk é convertido em embedding.
- [ ] Os vetores são persistidos na collection configurada.
- [ ] O processo informa quantidade de documentos carregados ou falha com mensagem clara.

### Busca

- [ ] A pergunta é convertida pelo mesmo modelo de embeddings usado na ingestão.
- [ ] A busca retorna exatamente os 10 resultados mais relevantes configurados com `k=10`.
- [ ] O contexto enviado à LLM contém apenas texto recuperado do banco.
- [ ] O prompt exige resposta exclusiva baseada no contexto.
- [ ] A LLM responde a frase exata de ausência de informação quando necessário.

### CLI

- [ ] `python src/chat.py` inicia uma sessão interativa.
- [ ] Perguntas válidas recebem respostas do PDF.
- [ ] Perguntas externas recebem a mensagem de ausência de informação.
- [ ] Opiniões e interpretações não são produzidas além do texto.
- [ ] O encerramento da sessão funciona de forma previsível.

## 6. Validações sugeridas

Executar pelo menos cinco categorias de teste:

1. Pergunta direta sobre uma informação explícita no PDF.
2. Pergunta com reformulação, mas sobre o mesmo conteúdo.
3. Pergunta cuja resposta exige combinar diferentes chunks.
4. Pergunta sobre assunto conhecido, mas não presente no PDF.
5. Pergunta vaga ou opinativa, como solicitar uma interpretação ou avaliação.

Em todas as categorias fora do contexto, o resultado esperado é:

```text
Não tenho informações necessárias para responder sua pergunta.
```

Também registrar manualmente o resultado das perguntas usadas na demonstração, pois o modelo de embedding e o modelo de chat podem alterar a qualidade da recuperação e da redação.

## 7. Documentação final

Atualizar o `README.md` com:

- Pré-requisitos.
- Criação e ativação do virtualenv.
- Instalação das dependências.
- Configuração do `.env`.
- Comando para subir o banco.
- Comando para executar a ingestão.
- Comando para iniciar o chat.
- Exemplo de resultado.
- Orientação para trocar ou remover uma collection após trocar o modelo de embedding.
- Limitação de que a resposta depende do conteúdo disponível no PDF.
