import pytest

from app.agent.browser_tool import BrowserTool


def fake_search(query):
    return [
        {
            "title": "Example Result",
            "url": "https://example.com",
            "snippet": f"Search result for: {query}",
        }
    ]


def test_browser_search():
    tool = BrowserTool(search_fn=fake_search)

    result = tool({
        "query": "latest AI models",
    })

    assert result["success"] is True
    assert result["query"] == "latest AI models"
    assert len(result["results"]) == 1
    assert result["results"][0]["title"] == "Example Result"


def test_browser_passes_query_to_search_provider():
    received = []

    def search(query):
        received.append(query)
        return []

    tool = BrowserTool(search_fn=search)

    tool({"query": "hello world"})

    assert received == ["hello world"]


def test_browser_requires_query():
    tool = BrowserTool(search_fn=fake_search)

    with pytest.raises(ValueError, match="query"):
        tool({"query": ""})


def test_browser_requires_string_query():
    tool = BrowserTool(search_fn=fake_search)

    with pytest.raises(TypeError, match="string"):
        tool({"query": 123})


def test_browser_requires_search_provider():
    tool = BrowserTool()

    with pytest.raises(
        RuntimeError,
        match="search provider",
    ):
        tool({"query": "test"})


def test_browser_requires_list_results():
    def invalid_search(query):
        return {"title": "invalid"}

    tool = BrowserTool(search_fn=invalid_search)

    with pytest.raises(TypeError, match="list"):
        tool({"query": "test"})


def test_browser_metadata():
    tool = BrowserTool(search_fn=fake_search)

    assert tool.name == "browser"
    assert "web" in tool.description.lower()