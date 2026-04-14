import pytest
from unittest.mock import patch, MagicMock, call
import link_resolver
import urllib.parse
import webbrowser
import os

# Fixtures for mocking external dependencies
@pytest.fixture
def mock_webbrowser_module():
    with patch.object(link_resolver, 'webbrowser') as mock_module:
        yield mock_module

@pytest.fixture
def mock_os_path_module():
    with patch.object(link_resolver, 'os.path') as mock_module:
        yield mock_module

@pytest.fixture
def valid_http_url():
    return "https://example.com/docs/intro"

@pytest.fixture
def valid_https_url():
    return "https://docs.example.com/guide"

@pytest.fixture
def invalid_url():
    return "htp://broken-link"

@pytest.fixture
def empty_link():
    return ""

@pytest.fixture
def relative_link():
    return "guide/page.html"

@pytest.fixture
def base_doc_path():
    return "/docs/root"

class TestValidateLink:
    @patch.object(link_resolver, 'urllib.parse')
    def test_validate_link_valid_http(self, mock_urllib, valid_http_url):
        # Arrange
        mock_urllib.urlparse.return_value.scheme = "http"
        mock_urllib.urlparse.return_value.netloc = "example.com"
        
        # Act
        result = link_resolver.validate_link(valid_http_url)
        
        # Assert
        assert result is True
        mock_urllib.urlparse.assert_called_once_with(valid_http_url)

    @patch.object(link_resolver, 'urllib.parse')
    def test_validate_link_valid_https(self, mock_urllib, valid_https_url):
        # Arrange
        mock_urllib.urlparse.return_value.scheme = "https"
        mock_urllib.urlparse.return_value.netloc = "docs.example.com"
        
        # Act
        result = link_resolver.validate_link(valid_https_url)
        
        # Assert
        assert result is True

    @patch.object(link_resolver, 'urllib.parse')
    def test_validate_link_invalid_format(self, mock_urllib, invalid_url):
        # Arrange
        mock_urllib.urlparse.return_value.scheme = "htp"
        mock_urllib.urlparse.return_value.netloc = ""
        
        # Act
        result = link_resolver.validate_link(invalid_url)
        
        # Assert
        assert result is False
        # Ensure urlparse was called
        mock_urllib.urlparse.assert_called()

class TestResolveLink:
    @patch.object(link_resolver, 'os.path')
    def test_resolve_link_absolute_url(self, mock_os, relative_link, valid_http_url):
        # Arrange
        mock_os.path.isabs.return_value = True
        
        # Act
        result = link_resolver.resolve_link(valid_http_url, "/any/path")
        
        # Assert
        assert result == valid_http_url
        mock_os.path.isabs.assert_called_once_with(valid_http_url)

    @patch.object(link_resolver, 'os.path')
    def test_resolve_link_relative_path(self, mock_os, relative_link, base_doc_path):
        # Arrange
        mock_os.path.isabs.return_value = False
        mock_os.path.join.return_value = os.path.join(base_doc_path, relative_link)
        
        # Act
        result = link_resolver.resolve_link(relative_link, base_doc_path)
        
        # Assert
        expected = os.path.join(base_doc_path, relative_link)
        assert result == expected
        mock_os.path.join.assert_called_with(base_doc_path, relative_link)

    @patch.object(link_resolver, 'os.path')
    def test_resolve_link_empty_link(self, mock_os, empty_link, base_doc_path):
        # Arrange
        
        # Act
        result = link_resolver.resolve_link(empty_link, base_doc_path)
        
        # Assert
        assert result == ""

class TestOpenLink:
    @patch.object(link_resolver, 'webbrowser')
    @patch.object(link_resolver, 'validate_link')
    def test_open_link_browser_enabled_happy_path(self, mock_validate, mock_webbrowser, valid_http_url):
        # Arrange
        mock_validate.return_value = True
        
        # Act
        result = link_resolver.open_link(valid_http_url, open_browser=True)
        
        # Assert
        assert result is True
        mock_webbrowser.open.assert_called_once_with(valid_http_url)

    @patch.object(link_resolver, 'validate_link')
    def test_open_link_browser_disabled(self, mock_validate, valid_http_url):
        # Arrange
        mock_validate.return_value = True
        
        # Act
        result = link_resolver.open_link(valid_http_url, open_browser=False)
        
        # Assert
        assert result is True
        # We check that we didn't try to open a browser in this specific scenario 
        # depending on internal logic, but here we verify the return value.
        assert link_resolver.validate_link.called

    @patch.object(link_resolver, 'validate_link')
    def test_open_link_invalid_url_fails(self, mock_validate, valid_http_url):
        # Arrange
        mock_validate.return_value = False
        
        # Act
        result = link_resolver.open_link(valid_http_url)
        
        # Assert
        assert result is False
        assert link_resolver.validate_link.called