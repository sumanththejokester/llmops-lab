from typing import Any, Callable

from app.agent.base_tool import BaseTool


class BrowserTool(BaseTool):
    name = "browser"
    description = (
        "Search the web and return relevant search results. "
        "Use this when current or external information is needed."
    )
    argument_schema = {
        "query": {
            "type": "string",
            "description": "Web search query.",
            "required": True,
        }
    }

    def __init__(
        self,
        search_fn: Callable[[str], list[dict[str, Any]]] | None = None,
    ):
        self.search_fn = search_fn

    def run(self, arguments: dict[str, Any]) -> Any:
        query = arguments.get("query")

        if not isinstance(query, str):
            raise TypeError("query must be a string.")

        query = query.strip()

        if not query:
            raise ValueError("query must not be empty.")

        if self.search_fn is None:
            raise RuntimeError(
                "No browser search provider has been configured."
            )

        results = self.search_fn(query)

        if not isinstance(results, list):
            raise TypeError("Browser search provider must return a list.")

        return {
            "success": True,
            "query": query,
            "results": results,
        }