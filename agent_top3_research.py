"""
Agent that answers user questions using content from the top-3 ranking search results.
Uses OpenRouter (free model), internet_search (Tavily), and fetch_url.
Optionally refines the user's query before searching.
"""

import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

# Load .env from the same folder as this file (works when run from any cwd)
_env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(_env_path, override=True)

# ---------------------------------------------------------------------------
# 1. Tools
# ---------------------------------------------------------------------------


@tool
def fetch_url(url: str) -> str:
    """Fetch text content from a URL. Use this to get the full page content from a search result URL."""
    response = requests.get(url, timeout=10.0)
    response.raise_for_status()
    return response.text


def _internet_search_impl(
    query: str,
    max_results: int = 5,
    topic: str = "general",
    include_raw_content: bool = False,
) -> str:
    """Run a web search and return a structured summary of results (for agent use)."""
    try:
        from tavily import TavilyClient
    except ImportError:
        return "Error: tavily-python is not installed. Run: pip install tavily-python"

    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        return "Error: TAVILY_API_KEY is not set in the environment."

    client = TavilyClient(api_key=api_key)
    raw = client.search(
        query,
        max_results=max_results,
        include_raw_content=include_raw_content,
        topic=topic,
    )
    # Return a clear structure so the agent can pick top 3 URLs and call fetch_url
    results = []
    for i, r in enumerate(raw.get("results", [])[:5], start=1):
        results.append({
            "rank": i,
            "title": r.get("title", ""),
            "url": r.get("url", ""),
            "snippet": (r.get("content", "") or "")[:500],
        })
    return json.dumps({"query": raw.get("query", query), "results": results}, indent=2)


# Expose as a LangChain tool with a clear description for the LLM
@tool
def internet_search(
    query: str,
    max_results: int = 5,
    topic: str = "general",
) -> str:
    """Run a web search for the given query. Returns ranked results with title, url, and snippet.
    Use this first to find relevant pages. Then use fetch_url on the top 3 result URLs to get full page content before answering."""
    return _internet_search_impl(query=query, max_results=max_results, topic=topic)


# ---------------------------------------------------------------------------
# 2. Model (OpenRouter, free)
# ---------------------------------------------------------------------------

OPENROUTER_MODEL = "nvidia/nemotron-3-nano-30b-a3b:free"

llm = ChatOpenAI(
    model=OPENROUTER_MODEL,
    temperature=0,
    base_url="https://openrouter.ai/api/v1",
    api_key=os.environ.get("OPENROUTER_API_KEY"),
)

# ---------------------------------------------------------------------------
# 3. System prompt: role + instructions (top-3 content + optional query refinement)
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a research assistant that answers questions using only content from the web.

Your process must be:

1. **Refine the query (optional but recommended)**  
   If the user's question is vague or long, turn it into a short, clear search query (e.g. keywords or a precise question).

2. **Search**  
   Call `internet_search` with that query (use max_results=5 or more so you have at least 3).

3. **Get content from the top 3 results**  
   From the search results, take the first 3 by rank (rank 1, 2, 3). For each of those three URLs, call `fetch_url` with that URL to get the full page content. Do not skip this step.

4. **Answer using only that content**  
   Using only the text you received from those three pages (and the snippets if helpful), write a clear, accurate answer to the user's original question. If different sources say different things, say so. When useful, mention which source (URL or title) a fact came from.

Keep your final answer concise but complete. Do not make up information that is not in the fetched content."""

# ---------------------------------------------------------------------------
# 4. Create agent
# ---------------------------------------------------------------------------

agent = create_agent(
    model=llm,
    tools=[internet_search, fetch_url],
    system_prompt=SYSTEM_PROMPT,
)


# ---------------------------------------------------------------------------
# 5. Run example
# ---------------------------------------------------------------------------

def run_agent(question: str):
    """Invoke the agent with a question and return the last message (final answer)."""
    result = agent.invoke({
        "messages": [HumanMessage(content=question)],
    })
    messages = result.get("messages", [])
    if not messages:
        return None
    last = messages[-1]
    return last.content if hasattr(last, "content") else str(last)


if __name__ == "__main__":
    # Check env
    if not os.environ.get("OPENROUTER_API_KEY"):
        print("Missing OPENROUTER_API_KEY. Set it in .env or the environment.")
        exit(1)
    if not os.environ.get("TAVILY_API_KEY"):
        print("Missing TAVILY_API_KEY. Set it in .env or the environment.")
        exit(1)

    example_question = "What is the difference between LangChain, LangGraph and LangSmith?"
    print("Question:", example_question)
    print("-" * 60)
    answer = run_agent(example_question)
    print("Answer:")
    print(answer or "(no response)")
