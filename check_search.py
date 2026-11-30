from ddgs import DDGS

queries = [
    "Groq",
    "Gemini API",
    "Google AI Studio",
    "OpenRouter",
    "site:ai.google.dev Gemini",
    "site:openrouter.ai models"
]

for query in queries:
    print(f"\nQUERY: {query}")

    try:
        results = list(
            DDGS(timeout=30).text(
                query,
                max_results=3,
                backend="auto"
            )
        )

        for result in results:
            print(result.get("title"), result.get("href"))

        if not results:
            print("No results")

    except Exception as error:
        print("ERROR:", repr(error))