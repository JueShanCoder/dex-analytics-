"""
Codex API client for fetching DEX trading data
"""

import requests
from typing import Dict, List, Optional, Any
import json
from dataclasses import dataclass


@dataclass
class TokenEvent:
    """Data class for token event information"""
    address: str
    event_type: str
    event_display_type: str
    maker: str
    timestamp: int
    transaction_hash: str
    block_number: int
    token0_address: str
    token1_address: str
    quote_token: str
    liquidity_token: str
    price_usd: Optional[float] = None
    price_usd_total: Optional[float] = None
    amount_non_liquidity_token: Optional[float] = None


class CodexAPI:
    """Client for Codex GraphQL API"""

    def __init__(self, api_key: str = "8402e7e5e5019238a5e5cea977581e93fd71631e"):
        self.api_key = api_key
        self.base_url = "https://graph.codex.io/graphql"
        # Create a session with connection pooling
        self.session = requests.Session()
        # Configure connection pool
        adapter = requests.adapters.HTTPAdapter(
            pool_connections=10,
            pool_maxsize=10,
            max_retries=3,
            pool_block=False
        )
        self.session.mount('https://', adapter)
        self.session.mount('http://', adapter)
        self.headers = {
            'accept': '*/*',
            'accept-language': 'zh-CN,zh;q=0.9',
            'authorization': api_key,
            'content-type': 'application/json',
            'origin': 'https://o1.exchange',
            'priority': 'u=1, i',
            'referer': 'https://o1.exchange/',
            'sec-ch-ua': '"Google Chrome";v="141", "Not?A_Brand";v="8", "Chromium";v="141"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"macOS"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'cross-site',
            'user-agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36',
            'x-apollo-operation-name': 'query'
        }

    def get_token_events_for_maker(self, maker_address: str, limit: int = 200) -> List[TokenEvent]:
        """
        Get recent token events for a specific maker address

        Args:
            maker_address: The wallet address to query
            limit: Maximum number of events to return (default 200)

        Returns:
            List of TokenEvent objects
        """
        query = """
        query GetTokenEventsForMaker($cursor: String, $direction: RankingDirection, $limit: Int, $query: MakerEventsQueryInput!) {
          getTokenEventsForMaker(
            cursor: $cursor
            direction: $direction
            limit: $limit
            query: $query
          ) {
            cursor
            items {
              address
              baseTokenPrice
              blockHash
              blockNumber
              data {
                ... on BurnEventData {
                  amount0
                  amount0Shifted
                  amount1
                  amount1Shifted
                  tickLower
                  tickUpper
                  type
                }
                ... on MintEventData {
                  amount0
                  amount0Shifted
                  amount1
                  amount1Shifted
                  tickLower
                  tickUpper
                  type
                }
                ... on PoolBalanceChangedEventData {
                  amount0
                  amount0Shifted
                  amount1
                  amount1Shifted
                  liquidity0
                  liquidity1
                  protocolFeeAmount0
                  protocolFeeAmount1
                  sender
                  token0
                  token1
                  type
                }
                ... on SwapEventData {
                  amount0
                  amount0In
                  amount0Out
                  amount1
                  amount1In
                  amount1Out
                  amountNonLiquidityToken
                  priceBaseToken
                  priceBaseTokenTotal
                  priceUsd
                  priceUsdTotal
                  tick
                  type
                }
              }
              eventDisplayType
              eventType
              id
              labels {
                sandwich {
                  label
                  sandwichType
                  token0DrainedAmount
                  token1DrainedAmount
                }
                washtrade {
                  label
                }
              }
              liquidityToken
              logIndex
              maker
              networkId
              quoteToken
              timestamp
              token0Address
              token0PoolValueUsd
              token0SwapValueUsd
              token0ValueBase
              token1Address
              token1PoolValueUsd
              token1SwapValueUsd
              token1ValueBase
              transactionHash
              transactionIndex
              walletAge
              walletLabels
            }
          }
        }
        """

        variables = {
            "query": {
                "maker": maker_address,
                "eventType": "Swap"
            },
            "limit": limit,
            "direction": "DESC"
        }

        payload = {
            "query": query,
            "variables": variables,
            "operationName": "GetTokenEventsForMaker"
        }

        try:
            response = self.session.post(self.base_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()

            events = []
            if 'data' in data and 'getTokenEventsForMaker' in data['data']:
                items = data['data']['getTokenEventsForMaker'].get('items', [])
                for item in items:
                    event = TokenEvent(
                        address=item.get('address', ''),
                        event_type=item.get('eventType', ''),
                        event_display_type=item.get('eventDisplayType', ''),
                        maker=item.get('maker', ''),
                        timestamp=item.get('timestamp', 0),
                        transaction_hash=item.get('transactionHash', ''),
                        block_number=item.get('blockNumber', 0),
                        token0_address=item.get('token0Address', ''),
                        token1_address=item.get('token1Address', ''),
                        quote_token=item.get('quoteToken', ''),
                        liquidity_token=item.get('liquidityToken', '')
                    )

                    # Extract price data if available
                    if 'data' in item and item['data']:
                        swap_data = item['data']
                        event.price_usd = self._safe_float(swap_data.get('priceUsd'))
                        event.price_usd_total = self._safe_float(swap_data.get('priceUsdTotal'))
                        event.amount_non_liquidity_token = self._safe_float(swap_data.get('amountNonLiquidityToken'))

                    events.append(event)

            return events

        except Exception as e:
            print(f"Error fetching token events for maker: {e}")
            return []

    def filter_tokens(self, token_addresses: List[str]) -> Dict[str, Dict[str, Any]]:
        """
        Get token information for multiple tokens using filterTokens API

        Args:
            token_addresses: List of token addresses to query

        Returns:
            Dict mapping token address to token info including symbol
        """
        if not token_addresses:
            return {}

        query = """
        query filterTokens {
          filterTokens(
            tokens: %s
          ) {
            results {
              buyVolume24
              sellVolume24
              circulatingMarketCap
              createdAt
              holders
              liquidity
              token {
                info {
                  address
                  name
                  symbol
                }
                createdAt
                creatorAddress
                createTransactionHash
              }
              txnCount24
              walletAgeAvg
              walletAgeStd
            }
          }
        }
        """ % json.dumps(token_addresses)

        payload = {
            "query": query,
            "variables": {}
        }

        try:
            response = self.session.post(self.base_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()

            # Create a mapping of address -> token info
            token_map = {}
            if 'data' in data and 'filterTokens' in data['data']:
                results = data['data']['filterTokens'].get('results', [])
                for result in results:
                    if result and 'token' in result and 'info' in result['token']:
                        info = result['token']['info']
                        address = info['address'].lower()
                        token_map[address] = {
                            'address': address,
                            'name': info.get('name', ''),
                            'symbol': info.get('symbol', ''),
                            'market_cap': self._safe_float(result.get('circulatingMarketCap')),
                            'holders': result.get('holders', 0),
                            'liquidity': self._safe_float(result.get('liquidity')),
                            'creator_address': result['token'].get('creatorAddress'),
                            'created_at': result.get('createdAt')
                        }

            return token_map

        except Exception as e:
            print(f"Error fetching token info: {e}")
            return {}

    def get_token_events(self, token_address: str, network_id: int = 8453, limit: int = 200, direction: str = "ASC") -> List[Dict[str, Any]]:
        """
        Get token events for a specific token

        Args:
            token_address: The token contract address
            network_id: Network ID (default 8453 for Base)
            limit: Maximum number of events to return
            direction: Sort direction (ASC or DESC)

        Returns:
            List of token event dictionaries
        """
        query = """
        query GetTokenEvents($cursor: String, $direction: RankingDirection, $limit: Int, $query: EventsQueryInput!) {
          getTokenEvents(
            cursor: $cursor
            direction: $direction
            limit: $limit
            query: $query
          ) {
            cursor
            items {
              address
              baseTokenPrice
              blockHash
              blockNumber
              data {
                ... on BurnEventData {
                  amount0
                  amount0Shifted
                  amount1
                  amount1Shifted
                  tickLower
                  tickUpper
                  type
                }
                ... on MintEventData {
                  amount0
                  amount0Shifted
                  amount1
                  amount1Shifted
                  tickLower
                  tickUpper
                  type
                }
                ... on PoolBalanceChangedEventData {
                  amount0
                  amount0Shifted
                  amount1
                  amount1Shifted
                  liquidity0
                  liquidity1
                  protocolFeeAmount0
                  protocolFeeAmount1
                  sender
                  token0
                  token1
                  type
                }
                ... on SwapEventData {
                  amount0
                  amount0In
                  amount0Out
                  amount1
                  amount1In
                  amount1Out
                  amountNonLiquidityToken
                  priceBaseToken
                  priceBaseTokenTotal
                  priceUsd
                  priceUsdTotal
                  tick
                  type
                }
              }
              eventDisplayType
              eventType
              id
              labels {
                sandwich {
                  label
                  sandwichType
                  token0DrainedAmount
                  token1DrainedAmount
                }
                washtrade {
                  label
                }
              }
              liquidityToken
              logIndex
              maker
              networkId
              quoteToken
              timestamp
              token0Address
              token0PoolValueUsd
              token0SwapValueUsd
              token0ValueBase
              token1Address
              token1PoolValueUsd
              token1SwapValueUsd
              token1ValueBase
              transactionHash
              transactionIndex
              walletAge
              walletLabels
            }
          }
        }
        """

        variables = {
            "limit": limit,
            "query": {
                "networkId": network_id,
                "address": token_address,
                "eventType": "Swap"
            },
            "direction": direction
        }

        payload = {
            "query": query,
            "variables": variables,
            "operationName": "GetTokenEvents"
        }

        try:
            response = self.session.post(self.base_url, headers=self.headers, json=payload, timeout=30)
            response.raise_for_status()
            data = response.json()

            if 'data' in data and 'getTokenEvents' in data['data']:
                return data['data']['getTokenEvents'].get('items', [])

            return []

        except Exception as e:
            print(f"Error fetching token events: {e}")
            return []

    @staticmethod
    def _safe_float(value: Any) -> Optional[float]:
        """Safely convert value to float"""
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None