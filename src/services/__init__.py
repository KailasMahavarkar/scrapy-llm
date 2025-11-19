"""
External services - Search engines, user agent management.
"""

from src.services.search import SearchEngine
from src.services.user_agent import UserAgentManager, user_agent_manager

__all__ = [
    "SearchEngine",
    "UserAgentManager",
    "user_agent_manager",
]

