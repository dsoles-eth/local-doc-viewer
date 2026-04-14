import pytest
from unittest.mock import patch, MagicMock
import live_renderer
import json

# Fixtures for test data

@pytest.fixture
def valid_markdown_text():
    return "# Hello World\nThis is a test **markdown** document."

@pytest.fixture
def python_code_snippet():
    return "def hello():\n    print('Hello World')"

@pytest.fixture
def unsupported_language():
    return "unknown_language"

@pytest.fixture
def empty_code_block():
    return ""

# Test cases for render_markdown

def test_render_markdown_basic_structure():
    result = live_renderer.render_markdown("# Title")
    assert "<h1>Title</h1>" in result
    assert "<p>Title</p>" not in result

def test_render_markdown_with_html_entities():
    input_text = "5 < 10 and 10 > 5"
    result = live_renderer.render_markdown(input_text)
    assert "10 &gt; 5" in result or "5 &lt; 10" in result

def test_render_markdown_empty_string():
    result = live_renderer.render_markdown("")
    assert result == "" or "<p></p>" in result

# Test cases for render_code_block

def test_render_code_block_with_language():
    result = live_renderer.render_code_block("print('hi')", "python")
    assert "<pre" in result.lower()
    assert "python" in result.lower()

def test_render_code_block_missing_language():
    result = live_renderer.render_code_block("print('hi')")
    assert "<pre" in result.lower()
    assert "class" in result.lower() or "language" in result.lower()

def test_render_code_block_empty_content():
    result = live_renderer.render_code_block("", "js")
    assert "<pre>" in result or "&nbsp;" in result

# Test cases for fetch_theme_config (API Mocking)

@patch.object(live_renderer, 'requests')
def test_fetch_theme_config_success(mock_requests):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"theme": "dark", "font": "monospace"}
    mock_requests.get.return_value = mock_response
    
    result = live_renderer.fetch_theme_config()
    
    assert result["theme"] == "dark"
    mock_requests.get.assert_called_once_with("https://api.example.com/config")

@patch.object(live_renderer, 'requests')
def test_fetch_theme_config_network_error(mock_requests):
    mock_requests.get.side_effect = Exception("Network Error")
    
    result = live_renderer.fetch_theme_config()
    
    assert result is None or "error" in str(result).lower()

@patch.object(live_renderer, 'requests')
def test_fetch_theme_config_invalid_response(mock_requests):
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_requests.get.return_value = mock_response
    
    result = live_renderer.fetch_theme_config()
    
    assert result is None or "error" in str(result).lower() or "status_code" in str(result).lower()

# Additional tests for general functionality

@patch.object(live_renderer, 'requests')
def test_apply_syntax_highlighting(mock_requests):
    live_renderer.config = {"highlighter": "pygments"}
    mock_requests.get.return_value = MagicMock(status_code=200, json=lambda: {"rules": "active"})
    
    result = live_renderer.apply_syntax_highlighting("print(1)", "python")
    assert "<code" in result.lower()

def test_apply_syntax_highlighting_no_highlighter():
    live_renderer.config = {}
    result = live_renderer.apply_syntax_highlighting("print(1)", "python")
    assert result == "print(1)"

def test_render_markdown_invalid_utf8():
    try:
        live_renderer.render_markdown("Invalid \x89 chars")
    except (UnicodeDecodeError, TypeError):
        pass