"""
Shared fixtures for the cities tests.
"""
from unittest.mock import patch

import pytest


@pytest.fixture(autouse=True)
def state_exists():
    """
    City tests should not depend on the states data, so every state
    exists unless a test changes this mock's return value.
    """
    with patch('cities.query.sqry.exists', return_value=True,
               autospec=True) as mock_exists:
        yield mock_exists
