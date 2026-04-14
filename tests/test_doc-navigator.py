import pytest
from unittest import mock
from unittest.mock import patch, MagicMock, PropertyMock
import os
import json

import doc_navigator

@pytest.fixture
def mock_file_structure():
    """Provides a standardized mock for os.walk and os.listdir"""
    with patch.object(doc_navigator.os, 'walk', return_value=[
        ('/docs', ['sub1', 'sub2'], ['file1.md']),
        ('/docs/sub1', [], ['readme.md']),
        ('/docs/sub2', [], [])
    ]) as mock_walk, \
    patch.object(doc_navigator.os.path, 'exists', return_value=True), \
    patch.object(doc_navigator.os.path, 'join', side_effect=lambda *a: '/'.join(a)), \
    patch.object(doc_navigator.os.path, 'isfile', return_value=False), \
    patch.object(doc_navigator.os.path, 'isdir', return_value=True):
        yield {'walk': mock_walk, 'exists': mock_exists, 'join': mock_join}

@pytest.fixture
def mock_api_client():
    """Mocks the external API client used for fetching remote docs"""
    with patch.object(doc_navigator, 'requests') as mock_requests:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "metadata": {"title": "Remote Docs", "version": "1.0"},
            "entries": [{"path": "/remote/doc", "title": "Remote Entry"}]
        }
        mock_requests.get.return_value = mock_response
        yield mock_requests

@pytest.fixture
def mocked_read_file():
    """Simulates file reading without disk I/O"""
    with patch.object(doc_navigator, 'open', mock_open(read_data='# Header\nContent here'), create=True):
        yield

class TestDocNavigator:
    """Tests for the DocNavigator class"""

    @patch.object(doc_navigator.os, 'listdir')
    def test_navigator_init_success(self, mock_listdir):
        """Happy path: Navigator initializes with a valid path"""
        mock_listdir.return_value = ['docs']
        navigator = doc_navigator.DocNavigator('/root/docs')
        
        assert navigator.root_path == '/root/docs'
        assert navigator.structure is None
        assert mock_listdir.called
        assert mock_listdir.call_args_list == [mock.call('/root/docs')]

    @patch.object(doc_navigator.os, 'listdir')
    def test_navigator_init_custom_root(self, mock_listdir):
        """Happy path: Navigator initializes with custom root path"""
        mock_listdir.return_value = []
        nav = doc_navigator.DocNavigator('/custom/root')
        
        assert nav.root_path == '/custom/root'
        assert isinstance(nav, doc_navigator.DocNavigator)
        mock_listdir.assert_called_once_with('/custom/root')

    @patch.object(doc_navigator.os, 'listdir')
    def test_navigator_init_error_path(self, mock_listdir):
        """Error case: Navigator handles non-existent path gracefully"""
        mock_listdir.side_effect = FileNotFoundError("Path not found")
        nav = doc_navigator.DocNavigator('/nonexistent')
        
        assert nav.root_path == '/nonexistent'
        assert nav.structure is None
        mock_listdir.assert_called_once_with('/nonexistent')

    @patch.object(doc_navigator.os, 'walk')
    @patch.object(doc_navigator.os.path, 'exists')
    def test_load_structure_happy_path(self, mock_exists, mock_walk):
        """Happy path: Loads structure successfully"""
        nav = doc_navigator.DocNavigator('/root')
        mock_exists.return_value = True
        mock_walk.return_value = [('/root', ['sub'], ['file.md'])]
        
        nav.load_structure()
        
        assert nav.structure is not None
        assert 'sub' in nav.structure
        assert 'file.md' in nav.structure
        mock_walk.assert_called_once_with('/root')

    @patch.object(doc_navigator.os, 'walk')
    @patch.object(doc_navigator.os.path, 'exists')
    def test_load_structure_empty_tree(self, mock_exists, mock_walk):
        """Happy path: Handles empty directory structure"""
        nav = doc_navigator.DocNavigator('/empty')
        mock_exists.return_value = True
        mock_walk.return_value = []
        
        nav.load_structure()
        
        assert nav.structure == {}
        mock_walk.assert_called_once_with('/empty')