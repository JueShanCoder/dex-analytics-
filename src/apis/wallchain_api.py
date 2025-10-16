"""
Wallchain API client for fetching X (Twitter) score data
"""

import requests
from typing import Optional
from dataclasses import dataclass


@dataclass
class WallchainScore:
    """Data class for Wallchain score information"""
    username: str
    score: int


class WallchainAPI:
    """Client for Wallchain API"""

    def __init__(self):
        self.base_url = "https://api.wallchain.xyz/extension/x_score/score"
        # Create a session with connection pooling
        self.session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=5,
            pool_maxsize=5,
            max_retries=3,
            pool_block=False
        )
        self.session.mount('https://', adapter)
        self.session.mount('http://', adapter)

    def get_twitter_score(self, twitter_username: str) -> Optional[WallchainScore]:
        """
        Get Twitter/X score for a username

        Args:
            twitter_username: Twitter username (without @)

        Returns:
            WallchainScore object or None if not found
        """
        if not twitter_username:
            return None

        # Remove @ if present
        username = twitter_username.lstrip('@')

        try:
            url = f"{self.base_url}/{username}"
            response = self.session.get(url, timeout=10)

            if response.status_code == 200:
                data = response.json()
                return WallchainScore(
                    username=data.get('xUsername', username),
                    score=data.get('score', 0)
                )
            else:
                print(f"Failed to get score for {username}: HTTP {response.status_code}")
                return None

        except requests.exceptions.RequestException as e:
            print(f"Error fetching Wallchain score for {username}: {e}")
            return None
        except Exception as e:
            print(f"Unexpected error fetching Wallchain score for {username}: {e}")
            return None