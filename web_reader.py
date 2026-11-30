
import requests

from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from ipaddress import ip_address


MAX_CONTENT_LENGTH = 12000
MIN_CONTENT_LENGTH = 200
REQUEST_TIMEOUT = 15
MAX_RESPONSE_SIZE = 5 * 1024 * 1024

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def validate_url(url):

    if not isinstance(url, str):
        raise ValueError("URL must be a string.")

    url = url.strip()
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are supported.")

    if not parsed.hostname:
        raise ValueError("Invalid URL.")

    hostname = parsed.hostname.lower()

    if hostname == "localhost" or hostname.endswith(
        (".localhost", ".local")
    ):
        raise ValueError("Local addresses are not allowed.")

    try:
        address = ip_address(hostname)

        if not address.is_global:
            raise ValueError(
                "Private or reserved IP addresses are not allowed."
            )

    except ValueError as error:
        if "not allowed" in str(error):
            raise

    return url


def extract_page_content(html, url):

    soup = BeautifulSoup(html, "html.parser")

    title = (
        soup.title.get_text(" ", strip=True)
        if soup.title else ""
    )

    # Preserve documentation embedded in noscript/pre.
    embedded_content = ""

    noscript_pre = soup.select_one("noscript pre")

    if noscript_pre:
        embedded_content = noscript_pre.get_text(
            "\n",
            strip=True
        )

    # Remove unnecessary elements from normal page content.
    for element in soup([
        "script", "style", "noscript",
        "iframe", "svg", "nav", "footer",
        "header", "form", "button", "aside"
    ]):
        element.decompose()

    # Remove common page clutter.
    unwanted_selectors = [
        '[role="navigation"]',
        '[role="banner"]',
        '[role="contentinfo"]',
        ".sidebar",
        ".navigation",
        ".navbar",
        ".footer",
        ".header",
        ".advertisement",
        ".ads",
        ".cookie-banner",
        ".social-share"
    ]

    for selector in unwanted_selectors:
        for element in soup.select(selector):
            element.decompose()

    # Prefer actual article content.
    candidates = [
        soup.find("article"),
        soup.find("main"),
        soup.find(attrs={"role": "main"}),
        soup.body,
        soup
    ]

    main_content = next(
        (item for item in candidates if item is not None),
        soup
    )

    content_parts = []

    for element in main_content.find_all([
        "h1", "h2", "h3",
        "p", "li", "blockquote"
    ]):

        # Ignore nested duplicate elements.
        if element.find_parent(["li", "blockquote"]):
            continue

        text = element.get_text(" ", strip=True)

        if len(text) < 20:
            continue

        if element.name in ("h1", "h2", "h3"):
            content_parts.append(
                f"\n{'#' * int(element.name[1])} {text}\n"
            )

        elif element.name == "li":
            content_parts.append(f"- {text}")

        elif element.name == "blockquote":
            content_parts.append(f"> {text}")

        else:
            content_parts.append(text)

    content = "\n\n".join(content_parts)

    if not content.strip():
        content = main_content.get_text(
            separator="\n",
            strip=True
        )

    # Use embedded documentation if normal extraction is insufficient.
    if len(content.strip()) < MIN_CONTENT_LENGTH:
        content = embedded_content

    content = content[:MAX_CONTENT_LENGTH]

    # Extract useful links.
    links = []
    seen_links = set()

    for anchor in main_content.find_all("a", href=True):

        link_text = anchor.get_text(" ", strip=True)
        link_url = urljoin(url, anchor["href"])

        if not link_text:
            continue

        if urlparse(link_url).scheme not in ("http", "https"):
            continue

        if link_url in seen_links:
            continue

        seen_links.add(link_url)

        links.append({
            "text": link_text,
            "url": link_url
        })

        if len(links) >= 30:
            break

    return {
        "title": title,
        "url": url,
        "content": content,
        "content_length": len(content),
        "links": links,
        "truncated": (
            len(content) >= MAX_CONTENT_LENGTH
            or len(embedded_content) > MAX_CONTENT_LENGTH
        )
    }


def read_webpage(url):

    try:

        url = validate_url(url)

        response = requests.get(
            url,
            headers=HEADERS,
            timeout=REQUEST_TIMEOUT,
            allow_redirects=True,
            stream=True
        )

        response.raise_for_status()

        # Validate the final redirect destination too.
        validate_url(response.url)

        content_type = response.headers.get(
            "Content-Type", ""
        ).lower()

        if "text/html" not in content_type:
            response.close()

            return {
                "success": False,
                "error": f"Not an HTML webpage: {content_type}"
            }

        content = bytearray()

        for chunk in response.iter_content(chunk_size=65536):

            content.extend(chunk)

            if len(content) > MAX_RESPONSE_SIZE:
                response.close()

                return {
                    "success": False,
                    "error": "Webpage is too large to process."
                }

        response.close()

        html = content.decode(
            response.encoding or "utf-8",
            errors="replace"
        )

        page = extract_page_content(html, response.url)

        readable_content = page["content"].strip()

        if len(readable_content) < MIN_CONTENT_LENGTH:
            return {
                "success": False,
                "error": (
                    f"Insufficient readable content: "
                    f"{len(readable_content)} characters. "
                    f"At least {MIN_CONTENT_LENGTH} characters are required."
                )
            }

        return {
            "success": True,
            "status_code": response.status_code,
            **page
        }

    except requests.exceptions.Timeout:

        return {
            "success": False,
            "error": "Webpage request timed out."
        }

    except requests.exceptions.ConnectionError:

        return {
            "success": False,
            "error": "Could not connect to webpage."
        }

    except requests.exceptions.HTTPError as error:

        return {
            "success": False,
            "error": f"HTTP error: {error}"
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }
