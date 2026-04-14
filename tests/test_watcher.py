import pytest
from unittest.mock import patch, MagicMock, mock_open
import os
import watcher
from pathlib import Path

# Fixtures
@pytest.fixture
def mock_callback_handler():
    return MagicMock()

@pytest.fixture
def mock_api_response():
    return {"status": "success", "message": "Synced"}

@pytest.fixture
def mock_change_event():
    return {"file_path": "/docs/readme.md", "action": "modified", "timestamp": "2023-10-27T10:00:00"}

# Test Functions for start_watching
def test_start_watching_success(mock_callback_handler, mock_change_event):
    """Test happy path: starting watcher with valid directory."""
    with patch.object(watcher, 'os', wraps=os):
        with patch.object(watcher, 'threading', MagicMock()):
            result = watcher.start_watching("/tmp/test_dir", callback=mock_callback_handler)
            assert result is True
            mock_callback_handler.assert_not_called()

def test_start_watching_missing_directory(mock_callback_handler):
    """Test error path: starting watcher with non-existent directory."""
    with patch.object(watcher, 'os.path', MagicMock()):
        with patch.object(watcher.os.path, 'exists', return_value=False):
            result = watcher.start_watching("/nonexistent/path", callback=mock_callback_handler)
            assert result is False

def test_start_watching_already_active(mock_callback_handler):
    """Test error path: attempting to start watcher when already running."""
    with patch.object(watcher, '_is_watching', True):
        with patch.object(watcher, 'os', MagicMock()):
            result = watcher.start_watching("/tmp/test_dir", callback=mock_callback_handler)
            assert result is False

# Test Functions for stop_watching
def test_stop_watching_success():
    """Test happy path: successfully stopping the watcher."""
    with patch.object(watcher, '_is_watching', True):
        with patch.object(watcher, 'watcher_thread') as mock_thread:
            mock_thread.is_alive.return_value = True
            result = watcher.stop_watching()
            assert result is True
            mock_thread.join.assert_called()

def test_stop_watching_already_stopped():
    """Test error path: attempting to stop watcher when it's already inactive."""
    with patch.object(watcher, '_is_watching', False):
        result = watcher.stop_watching()
        assert result is False

def test_stop_watching_thread_exception():
    """Test error path: handling exceptions during thread join."""
    with patch.object(watcher, '_is_watching', True):
        with patch.object(watcher, 'watcher_thread') as mock_thread:
            mock_thread.is_alive.return_value = False
            mock_thread.join.side_effect = RuntimeError("Thread join failed")
            with patch.object(watcher, 'logging') as mock_logging:
                result = watcher.stop_watching()
                assert result is False
                mock_logging.error.assert_called_once()

# Test Functions for process_change_event
def test_process_change_event_valid(mock_change_event):
    """Test happy path: processing a valid file change event."""
    with patch.object(watcher, 'validate_event', return_value=True):
        result = watcher.process_change_event(mock_change_event)
        assert result == "processed"

def test_process_change_event_validation_failure(mock_change_event):
    """Test error path: skipping event due to validation failure."""
    mock_change_event['file_path'] = None
    with patch.object(watcher, 'validate_event', return_value=False):
        result = watcher.process_change_event(mock_change_event)
        assert result is None

def test_process_change_event_callback_exception():
    """Test error path: handling exceptions in the event callback."""
    def failing_callback(event):
        raise ValueError("Callback failed")
    
    with patch.object(watcher, 'validate_event', return_value=True):
        with patch.object(watcher, 'logging') as mock_logging:
            result = watcher.process_change_event(mock_change_event, callback=failing_callback)
            assert result is None
            mock_logging.exception.assert_called_once()

# Test Functions for sync_to_api
def test_sync_to_api_success(mock_change_event, mock_api_response):
    """Test happy path: successfully syncing changes to external API."""
    with patch.object(watcher, 'requests') as mock_requests:
        mock_requests.post.return_value.json.return_value