import httpx
import logging
from typing import Optional
from app.schemas import MetadataSearchResult

logger = logging.getLogger(__name__)

OPENLIBRARY_SEARCH_URL = "https://openlibrary.org/search.json"
OPENLIBRARY_API_URL = "https://openlibrary.org/api"
GOOGLE_BOOKS_API_URL = "https://www.googleapis.com/books/v1/volumes"


async def search_metadata(
    title: str = "", author: str = "", isbn: str = ""
) -> list[MetadataSearchResult]:
    results = []
    try:
        ol_results = await _search_openlibrary(title, author, isbn)
        results.extend(ol_results)
    except Exception as e:
        logger.warning(f"OpenLibrary 搜索失败: {e}")

    try:
        gb_results = await _search_google_books(title, author, isbn)
        results.extend(gb_results)
    except Exception as e:
        logger.warning(f"Google Books 搜索失败: {e}")

    seen = set()
    unique = []
    for r in results:
        key = (r.title.lower().strip(), r.author.lower().strip())
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique


async def fetch_metadata_by_id(source: str, source_id: str) -> Optional[MetadataSearchResult]:
    if source == "openlibrary":
        return await _fetch_openlibrary_detail(source_id)
    elif source == "google_books":
        return await _fetch_google_books_detail(source_id)
    return None


async def _search_openlibrary(
    title: str = "", author: str = "", isbn: str = ""
) -> list[MetadataSearchResult]:
    params = {}
    if isbn:
        params["isbn"] = isbn
    elif title or author:
        q = []
        if title:
            q.append(title)
        if author:
            q.append(f"author:{author}")
        params["q"] = " ".join(q)
    else:
        return []

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(OPENLIBRARY_SEARCH_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    results = []
    for doc in data.get("docs", [])[:10]:
        cover_url = ""
        if doc.get("cover_i"):
            cover_url = f"https://covers.openlibrary.org/b/id/{doc['cover_i']}-M.jpg"

        results.append(
            MetadataSearchResult(
                title=doc.get("title", ""),
                author=", ".join(doc.get("author_name", [])[:3]),
                description="",
                isbn=doc.get("isbn", [""])[0] if doc.get("isbn") else "",
                publisher=doc.get("publisher", [""])[0] if doc.get("publisher") else "",
                publish_date=str(doc.get("first_publish_year", "")),
                language=doc.get("language", [""])[0] if doc.get("language") else "",
                page_count=doc.get("number_of_pages_median", 0) or 0,
                rating=doc.get("ratings_average", 0) or 0,
                cover_url=cover_url,
                source_id=doc.get("key", ""),
                source_name="openlibrary",
            )
        )
    return results


async def _fetch_openlibrary_detail(work_key: str) -> Optional[MetadataSearchResult]:
    if not work_key.startswith("/works/"):
        work_key = f"/works/{work_key}"

    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"https://openlibrary.org{work_key}.json")
        resp.raise_for_status()
        data = resp.json()

        description = ""
        desc = data.get("description")
        if isinstance(desc, dict):
            description = desc.get("value", "")
        elif isinstance(desc, str):
            description = desc

        cover_url = ""
        if data.get("covers"):
            cover_url = f"https://covers.openlibrary.org/b/id/{data['covers'][0]}-M.jpg"

        return MetadataSearchResult(
            title=data.get("title", ""),
            author="",
            description=description,
            isbn="",
            publisher="",
            publish_date="",
            language="",
            page_count=0,
            rating=0.0,
            cover_url=cover_url,
            source_id=work_key,
            source_name="openlibrary",
        )


async def _search_google_books(
    title: str = "", author: str = "", isbn: str = ""
) -> list[MetadataSearchResult]:
    q_parts = []
    if isbn:
        q_parts.append(f"isbn:{isbn}")
    if title:
        q_parts.append(f"intitle:{title}")
    if author:
        q_parts.append(f"inauthor:{author}")

    if not q_parts:
        return []

    params = {"q": " ".join(q_parts), "maxResults": 10}
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(GOOGLE_BOOKS_API_URL, params=params)
        resp.raise_for_status()
        data = resp.json()

    results = []
    for item in data.get("items", []):
        vol = item.get("volumeInfo", {})
        img = vol.get("imageLinks", {})
        cover_url = img.get("medium", img.get("thumbnail", ""))

        results.append(
            MetadataSearchResult(
                title=vol.get("title", ""),
                author=", ".join(vol.get("authors", [])[:3]),
                description=vol.get("description", ""),
                isbn=(
                    [i["identifier"] for i in vol.get("industryIdentifiers", []) if i.get("type") == "ISBN_13"]
                    or [""]
                )[0],
                publisher=vol.get("publisher", ""),
                publish_date=vol.get("publishedDate", ""),
                language=vol.get("language", ""),
                page_count=vol.get("pageCount", 0) or 0,
                rating=vol.get("averageRating", 0) or 0,
                cover_url=cover_url,
                source_id=item.get("id", ""),
                source_name="google_books",
            )
        )
    return results


async def _fetch_google_books_detail(volume_id: str) -> Optional[MetadataSearchResult]:
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(f"{GOOGLE_BOOKS_API_URL}/{volume_id}")
        resp.raise_for_status()
        item = resp.json()

    vol = item.get("volumeInfo", {})
    img = vol.get("imageLinks", {})
    cover_url = img.get("medium", img.get("thumbnail", ""))

    return MetadataSearchResult(
        title=vol.get("title", ""),
        author=", ".join(vol.get("authors", [])[:3]),
        description=vol.get("description", ""),
        isbn=(
            [i["identifier"] for i in vol.get("industryIdentifiers", []) if i.get("type") == "ISBN_13"]
            or [""]
        )[0],
        publisher=vol.get("publisher", ""),
        publish_date=vol.get("publishedDate", ""),
        language=vol.get("language", ""),
        page_count=vol.get("pageCount", 0) or 0,
        rating=vol.get("averageRating", 0) or 0,
        cover_url=cover_url,
        source_id=volume_id,
        source_name="google_books",
    )