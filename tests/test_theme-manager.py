import pytest
from unittest.mock import patch, MagicMock, PropertyMock
import theme_manager


class TestThemeManager:
    """Test suite for the ThemeManager class in theme_manager module."""

    @pytest.fixture
    def manager(self):
        """Provide a fresh ThemeManager instance for each test."""
        return theme_manager.ThemeManager()

    @pytest.fixture
    def mock_api_response(self):
        """Mock return value for external API calls."""
        return {"themes": ["dark", "light", "high_contrast"]}

    @pytest.fixture
    def mock_api(self):
        """Patch the external requests.get call used by the manager."""
        with patch('theme_manager.requests.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"themes": ["dark", "light"]}
            mock_get.return_value = mock_response
            yield mock_get

    @pytest.fixture
    def manager_with_remote(self, manager):
        """Provide a manager instance pre-loaded with remote themes."""
        with patch.object(manager, 'fetch_remote_themes', return_value=True):
            manager.sync_themes()
            yield manager

    # --- Tests for set_theme method ---

    def test_set_theme_valid_light(self, manager):
        """Test setting theme to valid light mode."""
        manager.set_theme('light')
        assert manager.get_theme() == 'light'

    def test_set_theme_valid_dark(self, manager):
        """Test setting theme to valid dark mode."""
        manager.set_theme('dark')
        assert manager.get_theme() == 'dark'

    def test_set_theme_invalid_mode_raises(self, manager):
        """Test that setting an invalid theme raises ValueError."""
        with pytest.raises(ValueError):
            manager.set_theme('neon_gothic')

    # --- Tests for get_theme method ---

    def test_get_theme_default(self, manager):
        """Test that default theme is light."""
        assert manager.get_theme() == 'light'

    def test_get_theme_after_set(self, manager):
        """Test that theme reflects changes after setting."""
        manager.set