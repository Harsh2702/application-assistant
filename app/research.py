"""Company research with Tavily, cached per company."""
import json
import sqlite3
from contextlib import closing

from tavily import TavilyClient

from app.config import TAVILY_API_KEY
from app.scoring import ROOT

CACHE = ROOT / "research_cache.db"


def has_key() -> bool:
    return (TAVILY_API_KEY or "").startswith("tvly")


def search(query: str) -> dict:
    """Tavily writes a short answer itself, so no Groq tokens are spent on research."""
    return TavilyClient(api_key=TAVILY_API_KEY).search(query=query, max_results=4, include_answer=True)


def research(company: str) -> dict:
    """Returns {"summary", "sources"}. Raises if nothing reliable could be fetched."""
    key = company.strip().lower()
    with closing(sqlite3.connect(CACHE)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS company (name TEXT PRIMARY KEY, data TEXT)")
        row = db.execute("SELECT data FROM company WHERE name = ?", (key,)).fetchone()
    if row:
        return json.loads(row[0])
    if not has_key():
        raise RuntimeError("TAVILY_API_KEY in .env is not a real Tavily key")

    answers, results = [], []
    for query in (f'What does the company "{company}" in India do?',
                  f'"{company}" AI machine learning data science work',
                  f'"{company}" recent news product launch'):
        response = search(query)
        answers.append((response.get("answer") or "").strip())
        results += response["results"]
    summary = " ".join(a[:400] for a in answers if a)
    if not results or not summary:
        raise RuntimeError("no useful search results")
    data = {"summary": summary, "sources": list(dict.fromkeys(r["url"] for r in results))[:3]}
    with closing(sqlite3.connect(CACHE)) as db, db:
        db.execute("INSERT OR REPLACE INTO company VALUES (?, ?)", (key, json.dumps(data)))
    return data
