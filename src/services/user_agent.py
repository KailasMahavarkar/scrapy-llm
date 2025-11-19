"""
User Agent Manager - Manages and provides user agents from the user-agents library.
"""
import random
from typing import List, Dict, Optional
from user_agents import parse as parse_user_agent
import logging

logger = logging.getLogger(__name__)


class UserAgentManager:
    """Manages user agents for web scraping."""
    
    # Predefined user agent strings categorized by device/browser
    USER_AGENTS = {
        "chrome_desktop": [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
        ],
        "firefox_desktop": [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (X11; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0",
        ],
        "safari_desktop": [
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Safari/605.1.15",
        ],
        "chrome_mobile": [
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/120.0.6099.119 Mobile/15E148 Safari/604.1",
            "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.6099.210 Mobile Safari/537.36",
            "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) CriOS/119.0.6045.169 Mobile/15E148 Safari/604.1",
        ],
        "firefox_mobile": [
            "Mozilla/5.0 (Android 13; Mobile; rv:121.0) Gecko/121.0 Firefox/121.0",
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) FxiOS/121.0 Mobile/15E148 Safari/605.1.15",
        ],
        "safari_mobile": [
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1",
            "Mozilla/5.0 (iPad; CPU OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1",
            "Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1",
        ],
        "edge_desktop": [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0",
        ],
    }
    
    def __init__(self):
        """Initialize user agent manager."""
        self._agents_list: Optional[List[Dict[str, str]]] = None
        self._generate_agents_list()
    
    def _generate_agents_list(self):
        """Generate list of all user agents with metadata."""
        agents = []
        agent_id = 0
        
        for category, ua_strings in self.USER_AGENTS.items():
            for ua_string in ua_strings:
                try:
                    ua = parse_user_agent(ua_string)
                    agents.append({
                        "id": agent_id,
                        "user_agent": ua_string,
                        "category": category,
                        "browser": f"{ua.browser.family} {ua.browser.version_string}".strip(),
                        "os": f"{ua.os.family} {ua.os.version_string}".strip(),
                        "device": ua.device.family if ua.device.family else "Desktop",
                        "is_mobile": ua.is_mobile,
                        "is_tablet": ua.is_tablet,
                        "is_bot": ua.is_bot
                    })
                    agent_id += 1
                except Exception as e:
                    logger.warning(f"Failed to parse user agent {ua_string}: {e}")
                    agents.append({
                        "id": agent_id,
                        "user_agent": ua_string,
                        "category": category,
                        "browser": "Unknown",
                        "os": "Unknown",
                        "device": "Unknown",
                        "is_mobile": False,
                        "is_tablet": False,
                        "is_bot": False
                    })
                    agent_id += 1
        
        self._agents_list = agents
        logger.info(f"Generated {len(agents)} user agents")
    
    def get_agent_by_id(self, agent_id: int) -> Optional[str]:
        """
        Get user agent string by ID.
        
        Args:
            agent_id: User agent ID
        
        Returns:
            User agent string or None if not found
        """
        if self._agents_list and 0 <= agent_id < len(self._agents_list):
            return self._agents_list[agent_id]["user_agent"]
        return None
    
    def get_random_agent(self, category: Optional[str] = None) -> str:
        """
        Get a random user agent string.
        
        Args:
            category: Optional category filter (e.g., "chrome_desktop", "safari_mobile")
        
        Returns:
            Random user agent string
        """
        if category and category in self.USER_AGENTS:
            return random.choice(self.USER_AGENTS[category])
        elif self._agents_list:
            return random.choice(self._agents_list)["user_agent"]
        else:
            # Fallback default
            return "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    
    def get_random_desktop(self) -> str:
        """Get a random desktop user agent."""
        categories = ["chrome_desktop", "firefox_desktop", "safari_desktop", "edge_desktop"]
        category = random.choice(categories)
        return self.get_random_agent(category)

    def list_agents(self, category: Optional[str] = None, device_type: Optional[str] = None) -> List[Dict[str, str]]:
        """
        List all user agents with optional filtering.
        
        Args:
            category: Optional category filter (e.g., "chrome_desktop")
            device_type: Optional device type filter ("mobile", "desktop", "tablet")
        
        Returns:
            List of user agent dictionaries
        """
        agents = self._agents_list or []
        
        if category:
            agents = [a for a in agents if a["category"] == category]
        
        if device_type:
            if device_type.lower() == "mobile":
                agents = [a for a in agents if a["is_mobile"]]
            elif device_type.lower() == "tablet":
                agents = [a for a in agents if a["is_tablet"]]
            elif device_type.lower() == "desktop":
                agents = [a for a in agents if not a["is_mobile"] and not a["is_tablet"]]
        
        return agents
    
    def get_agent_info(self, agent_id: int) -> Optional[Dict[str, str]]:
        """
        Get detailed info about a specific user agent.
        
        Args:
            agent_id: User agent ID
        
        Returns:
            User agent info dictionary or None if not found
        """
        if self._agents_list and 0 <= agent_id < len(self._agents_list):
            return self._agents_list[agent_id]
        return None


# Global instance
user_agent_manager = UserAgentManager()

