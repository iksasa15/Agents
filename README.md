# Top-3 Research Agent

Agent that answers user questions using **content from the top-3 ranking search results**. It can optionally refine the user's query before searching.

## Requirements

- **OpenRouter** (LLM): [OpenRouter.ai](https://openrouter.ai) — free tier, model `nvidia/nemotron-3-nano-30b-a3b:free`
- **Tavily** (search): [Tavily](https://tavily.com) — free tier for web search

## Setup

1. **Create a virtual environment (recommended)**

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Environment variables**

   - Copy `.env.example` to `.env`
   - Set `OPENROUTER_API_KEY` (from [OpenRouter Keys](https://openrouter.ai/keys))
   - Set `TAVILY_API_KEY` (from [Tavily](https://tavily.com))

   ```bash
   cp .env.example .env
   # Edit .env and add your keys
   ```

## Run

**سطر الأوامر (مثال واحد):**
```bash
python agent_top3_research.py
```
This runs the example question: *"What is the difference between LangChain, LangGraph and LangSmith?"*

**واجهة ويب (Streamlit):**
```bash
streamlit run streamlit_app.py
```
Then open the URL shown (e.g. http://localhost:8501) in your browser. Type your question in the chat box; the agent will search, fetch the top 3 results, and answer from their content.

## Use in code

```python
from agent_top3_research import agent, run_agent
from langchain_core.messages import HumanMessage

# Option 1: get only the final answer text
answer = run_agent("Your question here?")
print(answer)

# Option 2: full agent result (all messages, including tool calls)
result = agent.invoke({"messages": [HumanMessage(content="Your question here?")]})
for msg in result.get("messages", []):
    print(msg)
```

## How it works

1. **Optional query refinement** — The agent may rephrase the user question into a better search query.
2. **Search** — Calls `internet_search(query)` (Tavily) to get ranked results.
3. **Top 3 content** — For the first 3 results, calls `fetch_url(url)` to get full page text.
4. **Answer** — Synthesizes an answer from that content and cites sources when useful.

## Tools

| Tool             | Purpose                                                |
|------------------|--------------------------------------------------------|
| `internet_search`| Web search (Tavily); returns ranked results with URLs. |
| `fetch_url`      | Fetches full text content from a given URL.            |

## Model

- **OpenRouter** model: `nvidia/nemotron-3-nano-30b-a3b:free` (tool-calling capable, free tier).

To use a paid model, change `OPENROUTER_MODEL` in `agent_top3_research.py` and ensure you have credits on OpenRouter.
