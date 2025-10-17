"""
Zora Profile API client for fetching creator profile data
"""

import requests
from typing import Dict, Optional, Any
from dataclasses import dataclass


@dataclass
class ZoraProfile:
    """Data class for Zora profile information"""
    profile_id: str
    display_name: str
    handle: str
    bio: str
    creator_coin_address: Optional[str] = None
    twitter_username: Optional[str] = None
    twitter_follower_count: Optional[int] = None
    farcaster_username: Optional[str] = None
    farcaster_follower_count: Optional[int] = None
    tiktok_username: Optional[str] = None
    tiktok_follower_count: Optional[int] = None
    instagram_username: Optional[str] = None
    instagram_follower_count: Optional[int] = None
    market_cap: Optional[float] = None
    market_cap_delta_24h: Optional[float] = None
    total_volume: Optional[float] = None
    volume_24h: Optional[float] = None
    unique_holders: Optional[int] = None
    is_verified: bool = False


class ZoraAPI:
    """Client for Zora GraphQL API"""

    def __init__(self):
        self.base_url = "https://api.zora.co/universal/graphql"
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
        self.headers = {
            'accept': 'multipart/mixed, application/json',
            'accept-language': 'zh-CN,zh;q=0.9',
            'content-type': 'application/json',
            'origin': 'https://zora.co',
            'priority': 'u=1, i',
            'referer': 'https://zora.co/',
            'sec-ch-ua': '"Chromium";v="140", "Not=A?Brand";v="24", "Google Chrome";v="140"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-site',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36',
            'x-posthog-distinct-id': '019955a6-873b-73c7-b46f-1133d44aab3e'
        }

    def get_profile_by_symbol(self, symbol: str) -> Optional[ZoraProfile]:
        """
        Get Zora profile by creator token symbol

        Args:
            symbol: The creator token symbol/profile ID

        Returns:
            ZoraProfile object or None if not found
        """
        query = """
        query UserProfileWebQuery($profileId: String!) {
          profile(profileId: $profileId) {
            __typename
            id
            __isIGraphQLProfile
            profileId
            bio
            handle
            displayName
            isUnverifiedCreator
            creatorCoin {
              address
              chainId
              marketCap
              marketCapDelta24h
              totalVolume
              volume24h
              uniqueHolders
              poolCurrencyToken {
                address
                decimals
              }
            }
            socialAccounts {
              twitter {
                username
                followerCount
              }
              farcaster {
                username
                followerCount
              }
              tiktok {
                username
                followerCount
              }
              instagram {
                username
                followerCount
              }
            }
          }
        }
        """

        variables = {
            "profileId": symbol
        }

        payload = {
            "hash": "88af71c6828c0d2b7fe9c03100268f36",
            "variables": variables,
            "operationName": "UserProfileWebQuery"
        }

        try:
            response = self.session.post(self.base_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()

            if 'data' in data and 'profile' in data['data'] and data['data']['profile']:
                profile_data = data['data']['profile']

                profile = ZoraProfile(
                    profile_id=profile_data.get('profileId', ''),
                    display_name=profile_data.get('displayName', ''),
                    handle=profile_data.get('handle', ''),
                    bio=profile_data.get('bio', ''),
                    is_verified=not profile_data.get('isUnverifiedCreator', True)
                )

                # Extract creator coin data
                if 'creatorCoin' in profile_data and profile_data['creatorCoin']:
                    coin_data = profile_data['creatorCoin']
                    profile.creator_coin_address = coin_data.get('address')
                    profile.market_cap = self._safe_float(coin_data.get('marketCap'))
                    profile.market_cap_delta_24h = self._safe_float(coin_data.get('marketCapDelta24h'))
                    profile.total_volume = self._safe_float(coin_data.get('totalVolume'))
                    profile.volume_24h = self._safe_float(coin_data.get('volume24h'))
                    profile.unique_holders = self._safe_int(coin_data.get('uniqueHolders'))

                # Extract social accounts - only add fields that have values
                if 'socialAccounts' in profile_data and profile_data['socialAccounts']:
                    social = profile_data['socialAccounts']

                    # Twitter
                    if social.get('twitter'):
                        twitter_data = social['twitter']
                        if twitter_data and twitter_data.get('username'):
                            profile.twitter_username = twitter_data['username']
                            profile.twitter_follower_count = self._safe_int(twitter_data.get('followerCount'))

                    # Farcaster
                    if social.get('farcaster'):
                        farcaster_data = social['farcaster']
                        if farcaster_data and farcaster_data.get('username'):
                            profile.farcaster_username = farcaster_data['username']
                            profile.farcaster_follower_count = self._safe_int(farcaster_data.get('followerCount'))

                    # TikTok
                    if social.get('tiktok'):
                        tiktok_data = social['tiktok']
                        if tiktok_data and tiktok_data.get('username'):
                            profile.tiktok_username = tiktok_data['username']
                            profile.tiktok_follower_count = self._safe_int(tiktok_data.get('followerCount'))

                    # Instagram
                    if social.get('instagram'):
                        instagram_data = social['instagram']
                        if instagram_data and instagram_data.get('username'):
                            profile.instagram_username = instagram_data['username']
                            profile.instagram_follower_count = self._safe_int(instagram_data.get('followerCount'))

                return profile

            return None

        except Exception as e:
            print(f"Error fetching Zora profile for {symbol}: {e}")
            return None

    @staticmethod
    def _safe_float(value: Any) -> Optional[float]:
        """Safely convert value to float"""
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None

    @staticmethod
    def _safe_int(value: Any) -> Optional[int]:
        """Safely convert value to int"""
        if value is None:
            return None
        try:
            return int(value)
        except (ValueError, TypeError):
            return None