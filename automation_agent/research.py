
from .web_search import search_web
from .web_reader import read_webpage

from urllib.parse import urlparse, urlunparse
import re


MAX_SOURCES = 3
MAX_SOURCE_CONTENT = 2500
MAX_TOTAL_CONTENT = 6500

OFFICIAL_DOMAINS = {
    "groq": ["groq.com"],
    "gemini": ["ai.google.dev", "aistudio.google.com"],
    "openrouter": ["openrouter.ai"],
}

SEARCH_QUERY_ALIASES = {
    "groq": "Groq API documentation",
    "gemini": "Gemini API",
    "openrouter": "OpenRouter API",
}

OFFICIAL_FALLBACKS = {
    "groq": {
        "title": "Groq Rate Limits Documentation",
        "url": "https://console.groq.com/docs/rate-limits",
        "snippet": "Official Groq API rate limits documentation.",
    },
    "gemini": {
        "title": "Gemini Developer API Pricing",
        "url": "https://ai.google.dev/gemini-api/docs/pricing",
        "snippet": "Official Google Gemini API pricing and free tier documentation.",
    },
    "openrouter": {
        "title": "OpenRouter Free Models",
        "url": "https://openrouter.ai/collections/free-models",
        "snippet": "Official OpenRouter collection of free models.",
    },
}


def extract_words(text):
    return set(re.findall(r"[a-zA-Z0-9]+", str(text).lower()))


def get_relevant_providers(queries):
    text = " ".join(queries).lower()

    return [
        provider
        for provider in OFFICIAL_DOMAINS
        if provider in text
    ]


def is_official_domain(domain, provider):
    return any(
        domain == official_domain
        or domain.endswith("." + official_domain)
        for official_domain in OFFICIAL_DOMAINS.get(provider, [])
    )


def normalize_url(url):
    try:
        parsed = urlparse(url)

        scheme = parsed.scheme.lower()
        domain = (parsed.hostname or "").lower()

        if domain.startswith("www."):
            domain = domain[4:]

        path = parsed.path.rstrip("/") or "/"

        return urlunparse((
            scheme,
            domain,
            path,
            "",
            "",
            ""
        ))

    except Exception:
        return url


def calculate_relevance(queries, title, snippet):
    title_words = extract_words(title)
    snippet_words = extract_words(snippet)

    scores = []

    for query in queries:
        query_words = extract_words(query)

        if not query_words:
            continue

        title_score = len(query_words & title_words)
        snippet_score = len(query_words & snippet_words)

        scores.append(title_score * 3 + snippet_score)

    return max(scores, default=0)


def assess_source_quality(url, title, snippet, queries):
    parsed = urlparse(url)
    domain = (parsed.hostname or "").lower()
    path = parsed.path.lower()

    score = 0
    source_type = "general"
    official_for = []

    providers = get_relevant_providers(queries)

    for provider in providers:
        if is_official_domain(domain, provider):
            score += 12
            official_for.append(provider)

    if official_for:
        source_type = "official"

    elif domain.endswith(".gov") or domain.endswith(".gov.in"):
        score += 5
        source_type = "government"

    elif domain.endswith(".edu") or domain.endswith(".ac.in"):
        score += 5
        source_type = "educational"

    documentation_paths = (
        "/docs",
        "/documentation",
        "/reference",
        "/api",
        "/guide",
        "/pricing",
        "/rate-limits"
    )

    if any(marker in path for marker in documentation_paths):
        score += 2

        if source_type == "general":
            source_type = "documentation"

    if domain.startswith((
        "docs.",
        "developer.",
        "developers.",
        "support.",
        "api."
    )):
        score += 2

        if source_type == "general":
            source_type = "documentation"

    return {
        "score": score,
        "type": source_type,
        "official_for": official_for
    }


def prioritize_candidates(candidates, providers):
    prioritized = []
    selected_urls = set()

    # First, select one official source for each provider.
    for provider in providers:
        for candidate in candidates:
            canonical_url = candidate["canonical_url"]

            if canonical_url in selected_urls:
                continue

            if provider in candidate["official_for"]:
                prioritized.append(candidate)
                selected_urls.add(canonical_url)
                break

    # Then add relevant non-official sources.
    for candidate in candidates:
        canonical_url = candidate["canonical_url"]

        if canonical_url in selected_urls:
            continue

        # Reject weak matches such as unrelated Gemini results.
        if candidate["relevance_score"] < 5:
            continue

        prioritized.append(candidate)
        selected_urls.add(canonical_url)

    return prioritized


def research_web(
    queries,
    max_sources=MAX_SOURCES,
    region="in-en",
    timelimit=None
):
    if isinstance(queries, str):
        queries = [queries]

    if not isinstance(queries, list):
        return {
            "success": False,
            "stage": "validation",
            "message": "Queries must be a string or list.",
            "sources": []
        }

    clean_queries = [
        query.strip()
        for query in queries
        if isinstance(query, str) and query.strip()
    ]

    clean_queries = list(dict.fromkeys(clean_queries))

    if not clean_queries:
        return {
            "success": False,
            "stage": "validation",
            "message": "At least one valid research query is required.",
            "sources": []
        }

    try:
        max_sources = int(max_sources)
    except (TypeError, ValueError):
        max_sources = MAX_SOURCES

    max_sources = max(1, min(max_sources, MAX_SOURCES))

    providers = get_relevant_providers(clean_queries)

    search_queries = [
        SEARCH_QUERY_ALIASES[provider]
        for provider in providers
    ]

    if not search_queries:
        search_queries = clean_queries

    # Search is attempted first, but fallback sources can work
    # even if the search provider returns no results.
    search_result = search_web(
        queries=search_queries,
        max_results=5,
        region=region,
        timelimit=timelimit
    )

    candidates = []
    search_errors = []

    if search_result.get("success"):
        search_results = search_result.get("results", [])
    else:
        search_results = []
        search_errors = search_result.get("errors", [])

    seen_candidate_urls = set()

    # Process normal search results.
    for result in search_results:
        canonical_url = normalize_url(result["url"])

        if canonical_url in seen_candidate_urls:
            continue

        seen_candidate_urls.add(canonical_url)

        relevance = calculate_relevance(
            clean_queries,
            result.get("title", ""),
            result.get("snippet", "")
        )

        quality = assess_source_quality(
            result["url"],
            result.get("title", ""),
            result.get("snippet", ""),
            clean_queries
        )

        candidate = dict(result)

        candidate["canonical_url"] = canonical_url
        candidate["relevance_score"] = relevance
        candidate["source_quality_score"] = quality["score"]
        candidate["source_type"] = quality["type"]
        candidate["official_for"] = quality["official_for"]
        candidate["combined_score"] = relevance + quality["score"]

        candidates.append(candidate)

    # Add official fallbacks only when search did not find
    # an official source for the requested provider.
    for provider in providers:
        has_official_source = any(
            provider in candidate["official_for"]
            for candidate in candidates
        )

        if has_official_source:
            continue

        fallback = OFFICIAL_FALLBACKS[provider]
        canonical_url = normalize_url(fallback["url"])

        if canonical_url in seen_candidate_urls:
            continue

        seen_candidate_urls.add(canonical_url)

        candidates.append({
            "title": fallback["title"],
            "url": fallback["url"],
            "domain": urlparse(fallback["url"]).netloc,
            "snippet": fallback["snippet"],
            "search_query": provider,
            "canonical_url": canonical_url,
            "relevance_score": 10,
            "source_quality_score": 12,
            "source_type": "official",
            "official_for": [provider],
            "combined_score": 22,
        })

    candidates.sort(
        key=lambda item: item["combined_score"],
        reverse=True
    )

    candidates = prioritize_candidates(candidates, providers)

    sources = []
    failed_sources = []
    seen_urls = set()
    total_content = 0

    for result in candidates:
        if len(sources) >= max_sources:
            break

        if total_content >= MAX_TOTAL_CONTENT:
            break

        page = read_webpage(result["url"])

        if not page["success"]:
            failed_sources.append({
                "title": result["title"],
                "url": result["url"],
                "error": page.get("error")
            })
            continue

        final_url = page["url"]
        canonical_final_url = normalize_url(final_url)

        if canonical_final_url in seen_urls:
            continue

        seen_urls.add(canonical_final_url)

        remaining = MAX_TOTAL_CONTENT - total_content
        content_limit = min(MAX_SOURCE_CONTENT, remaining)

        content = page["content"][:content_limit]

        if not content.strip():
            continue

        total_content += len(content)

        sources.append({
            "title": page["title"] or result["title"],
            "url": final_url,
            "domain": urlparse(final_url).netloc,
            "search_query": result["search_query"],
            "snippet": result["snippet"],
            "relevance_score": result["relevance_score"],
            "source_quality_score": result["source_quality_score"],
            "source_type": result["source_type"],
            "official_for": result["official_for"],
            "content": content,
            "content_length": len(content),
            "truncated": (
                page["truncated"]
                or len(content) < len(page["content"])
            )
        })

    return {
        "success": len(sources) > 0,
        "queries": search_result.get(
            "queries_searched",
            search_queries
        ),
        "total_search_results": search_result.get(
            "total_results",
            0
        ),
        "sources_read": len(sources),
        "sources_failed": len(failed_sources),
        "total_content_length": total_content,
        "sources": sources,
        "failed_sources": failed_sources,
        "search_errors": search_errors,
        "message": (
            "Research sources collected successfully."
            if sources
            else "No readable sources were found."
        )
    }
