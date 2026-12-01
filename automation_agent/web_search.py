
from ddgs import DDGS
from urllib.parse import urlparse


MAX_QUERIES = 5
MAX_RESULTS_PER_QUERY = 5
MAX_TOTAL_RESULTS = 15

SEARCH_BACKENDS = ["google", "bing", "auto"]


def search_web(queries, max_results=5, region="in-en", timelimit=None):

    if isinstance(queries, str):
        queries = [queries]

    if not isinstance(queries, list):
        return {
            "success": False,
            "results": [],
            "errors": ["Queries must be a string or list."],
            "message": "Invalid search queries."
        }

    clean_queries = []

    for query in queries:
        if isinstance(query, str):
            query = query.strip()

            if query and query not in clean_queries:
                clean_queries.append(query)

    clean_queries = clean_queries[:MAX_QUERIES]

    if not clean_queries:
        return {
            "success": False,
            "results": [],
            "errors": ["No valid search queries provided."],
            "message": "At least one search query is required."
        }

    try:
        max_results = max(
            1,
            min(int(max_results), MAX_RESULTS_PER_QUERY)
        )
    except (TypeError, ValueError):
        max_results = 5

    all_results = []
    errors = []
    seen_urls = set()

    try:
        with DDGS(timeout=30) as search_engine:

            for query in clean_queries:

                query_results = []
                selected_backend = None

                # Try another backend only when the previous one fails
                # or returns no results.
                for backend in SEARCH_BACKENDS:

                    try:
                        results = list(
                            search_engine.text(
                                query,
                                max_results=max_results,
                                backend=backend,
                                region=region,
                                timelimit=timelimit
                            )
                        )

                        if results:
                            query_results = results
                            selected_backend = backend
                            break

                    except Exception as error:
                        errors.append({
                            "query": query,
                            "backend": backend,
                            "error": repr(error)
                        })

                if not query_results:
                    continue

                print(
                    f"Search backend used: {selected_backend} | "
                    f"Query: {query}"
                )

                for item in query_results:

                    url = str(item.get("href") or "").strip()
                    title = str(item.get("title") or "").strip()
                    snippet = str(item.get("body") or "").strip()

                    if not url or not title:
                        continue

                    parsed_url = urlparse(url)

                    if parsed_url.scheme not in ("http", "https"):
                        continue

                    if url in seen_urls:
                        continue

                    seen_urls.add(url)

                    all_results.append({
                        "title": title,
                        "url": url,
                        "domain": parsed_url.netloc,
                        "snippet": snippet,
                        "search_query": query,
                        "search_backend": selected_backend
                    })

                    if len(all_results) >= MAX_TOTAL_RESULTS:
                        break

                if len(all_results) >= MAX_TOTAL_RESULTS:
                    break

    except Exception as error:
        return {
            "success": False,
            "queries_searched": clean_queries,
            "results": [],
            "errors": [repr(error)],
            "message": "Could not connect to the web search provider."
        }

    return {
        "success": bool(all_results),
        "queries_searched": clean_queries,
        "total_results": len(all_results),
        "results": all_results,
        "errors": errors,
        "message": (
            "Search completed."
            if all_results
            else "No search results were found."
        )
    }
