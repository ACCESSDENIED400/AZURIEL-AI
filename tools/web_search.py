from duckduckgo_search import DDGS


class WebSearchTool:
    @staticmethod
    def search(query, max_results=5):
        try:
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("href", ""),
                        "snippet": r.get("body", "")
                    })
            return {"success": True, "results": results, "query": query}
        except Exception as e:
            return {"success": False, "error": str(e), "query": query}

    @staticmethod
    def search_news(query, max_results=5):
        try:
            results = []
            with DDGS() as ddgs:
                for r in ddgs.news(query, max_results=max_results):
                    results.append({
                        "title": r.get("title", ""),
                        "url": r.get("url", ""),
                        "snippet": r.get("body", ""),
                        "date": r.get("date", "")
                    })
            return {"success": True, "results": results, "query": query}
        except Exception as e:
            return {"success": False, "error": str(e), "query": query}

    @staticmethod
    def format_results(search_data):
        if not search_data.get("success"):
            return f"Search failed: {search_data.get('error')}"
        results = search_data.get("results", [])
        if not results:
            return "No results found."
        formatted = []
        for i, r in enumerate(results, 1):
            formatted.append(f"{i}. **{r['title']}**\n   {r['snippet']}\n   URL: {r['url']}")
        return "\n\n".join(formatted)
