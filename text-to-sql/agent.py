from text_to_sql_core import _render_content, create_sql_agent, resolve_connection_uri

agent = create_sql_agent(resolve_connection_uri("sqlite"))


def main():
    print("Text-to-SQL listo. Escribe tu pregunta o `salir` para terminar.\n")

    while True:
        try:
            user_input = input("Tu pregunta> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSesion finalizada.")
            break

        if not user_input:
            continue

        if user_input.lower() in {"salir", "exit", "quit"}:
            print("Sesion finalizada.")
            break

        result = agent.invoke(
            {"messages": [{"role": "user", "content": user_input}]}
        )
        answer = _render_content(result["messages"][-1].content)
        print(f"\nAgente> {answer}\n")


if __name__ == "__main__":
    main()
