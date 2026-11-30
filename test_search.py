from ddgs import DDGS
import pprint

queries = [
    "Python programming best practices",
    "Python official documentation",
    "best practices for writing clean Python code"
]

with DDGS(timeout=20) as ddgs:
    for query in queries:
        print("\nQUERY:", query)

        try:
            results = list(ddgs.text(query, max_results=5))

            print("RESULT COUNT:", len(results))
            pprint.pp(results[:2])

        except Exception as error:
            print("ERROR:", repr(error))