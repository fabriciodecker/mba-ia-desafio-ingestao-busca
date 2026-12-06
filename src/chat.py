import os

from config import get_settings
from token_usage import TokenUsageCallbackHandler, estimate_tokens
from search import search_prompt
from ingest import ingest_pdf


def run_chat(provider: str):
    try:
        settings = get_settings(provider)
        chain = search_prompt(provider=provider)
    except Exception as exc:
        print(f"Não foi possível iniciar o chat: {exc}")
        return

    print("Digite sua pergunta ou 'sair' para retornar ao menu.")

    while True:
        try:
            print("\n*************")
            question = input("PERGUNTA: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not question:
            continue
        if question.lower() in {"sair", "exit", "quit"}:
            break

        try:
            usage_callback = TokenUsageCallbackHandler()
            answer = chain.invoke(
                question,
                config={"callbacks": [usage_callback]},
            )
            print("\n*************")
            print(f"RESPOSTA: {answer}")

            if usage_callback.usage:
                usage = usage_callback.usage
                print("\n*************")
                print(
                    f"TOKENS LLM (reportados pelo provedor): "
                    f"entrada {usage['input_tokens']}, "
                    f"saída {usage['output_tokens']}, "
                    f"total {usage['total_tokens']}."
                )
            else:
                print("TOKENS LLM: o provedor não retornou os metadados de uso.")

            embedding_model = (
                settings.google_embedding_model
                if settings.provider == "gemini"
                else settings.openai_embedding_model
            )
            estimated_tokens = estimate_tokens(question, embedding_model)
            print("\n*************")
            print(
                f"TOKENS DO EMBEDDING DA PERGUNTA "
                f"(estimativa tiktoken): ~{estimated_tokens}."
            )
        except Exception as exc:
            print(f"Erro ao processar a pergunta: {exc}")


def ingest_document(provider: str):
    try:
        pdf_path = input("Caminho do PDF: ").strip()
        if not pdf_path:
            print("Nenhum caminho informado.")
            return

        ingest_pdf(pdf_path, provider=provider)
    except (EOFError, KeyboardInterrupt):
        print()
    except Exception as exc:
        print(f"Erro durante a ingestão: {exc}")


def main():
    selected_provider = os.getenv("AI_PROVIDER", "openai").strip().lower()
    if selected_provider not in {"openai", "gemini"}:
        selected_provider = "openai"

    while True:
        try:
            print("\nMenu:")
            print(f"Provedor selecionado: {selected_provider}")
            print("1. Escolher provedor (OpenAI/Gemini)")
            print("2. Ingerir documento configurado em PDF_PATH")
            print("3. Ingerir novo documento")
            print("4. Fazer perguntas")
            print("5. Sair")
            option = input("Escolha uma opção: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if option == "1":
            try:
                print("1. OpenAI")
                print("2. Google Gemini")
                provider_option = input("Escolha o provedor: ").strip()
                providers = {"1": "openai", "2": "gemini"}
                provider = providers.get(provider_option)
                if provider is None:
                    print("Opção de provedor inválida.")
                    continue

                from config import get_settings

                get_settings(provider)
                selected_provider = provider
                print(f"Provedor selecionado: {selected_provider}")
            except Exception as exc:
                print(f"Não foi possível selecionar o provedor: {exc}")
        elif option == "2":
            try:
                ingest_pdf(provider=selected_provider)
            except Exception as exc:
                print(f"Erro durante a ingestão: {exc}")
        elif option == "3":
            ingest_document(selected_provider)
        elif option == "4":
            run_chat(selected_provider)
        elif option == "5":
            break
        elif option:
            print("Opção inválida.")


if __name__ == "__main__":
    main()