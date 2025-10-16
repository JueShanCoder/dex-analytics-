"""
Sniper address analyzer for Zora Creator Token trading
"""

from typing import List, Dict, Any, Optional, Set
from dataclasses import dataclass, field
from datetime import datetime
import time

from apis.codex_api import CodexAPI, TokenEvent
from apis.zora_api import ZoraAPI
from apis.wallchain_api import WallchainAPI
from utils.token_utils import (
    get_base_token_from_pair,
    is_zora_token,
    extract_token_symbol_from_address
)


@dataclass
class TokenTradeAnalysis:
    """Analysis result for a specific token"""
    token_address: str  # Base token address
    token_symbol: Optional[str] = None
    pair_address: Optional[str] = None  # Pool/Pair address
    sniper_position: Optional[int] = None  # Position in first 15 trades (1-based)
    sniper_buy_price_per_token: Optional[float] = None  # Price per token in USD
    sniper_buy_amount: Optional[float] = None  # Amount of tokens bought
    sniper_buy_total_usd: Optional[float] = None  # Total USD spent
    sniper_buy_mc: Optional[float] = None  # Market cap at time of buy
    sniper_buy_timestamp: Optional[int] = None
    sniper_tx_hash: Optional[str] = None
    total_early_trades: int = 0
    early_trades_data: List[Dict[str, Any]] = field(default_factory=list)
    # Social data
    zora_profile_id: Optional[str] = None
    twitter_username: Optional[str] = None
    twitter_score: Optional[int] = None
    farcaster_username: Optional[str] = None
    follower_count: Optional[int] = None
    is_verified_creator: bool = False


@dataclass
class SniperAnalysisResult:
    """Complete analysis result for a sniper address"""
    sniper_address: str
    analysis_timestamp: str
    total_tokens_analyzed: int
    zora_tokens_found: int
    tokens_with_early_entry: int  # Tokens where sniper was in first 15 trades
    average_entry_position: Optional[float]
    token_analyses: List[TokenTradeAnalysis] = field(default_factory=list)


class SniperAnalyzer:
    """Analyzer for sniper trading patterns"""

    def __init__(self):
        self.codex_api = CodexAPI()
        self.zora_api = ZoraAPI()
        self.wallchain_api = WallchainAPI()

    def analyze_addresses(self, addresses: List[str]) -> List[SniperAnalysisResult]:
        """
        Analyze multiple sniper addresses

        Args:
            addresses: List of wallet addresses to analyze

        Returns:
            List of analysis results
        """
        results = []
        for address in addresses:
            print(f"\n分析地址: {address}")
            result = self.analyze_single_address(address)
            results.append(result)
            # Add small delay to avoid rate limiting
            time.sleep(0.5)

        return results

    def analyze_single_address(self, address: str) -> SniperAnalysisResult:
        """
        Analyze a single sniper address

        Args:
            address: Wallet address to analyze

        Returns:
            Analysis result
        """
        # Get recent transactions for the address
        print(f"获取最近交易记录...")
        events = self.codex_api.get_token_events_for_maker(address, limit=200)

        # Filter buy events
        buy_events = [e for e in events if e.event_display_type.lower() == "buy"]
        print(f"找到 {len(buy_events)} 笔买入交易")

        # Extract unique base tokens that are traded with ZORA
        zora_pairs = self._extract_zora_base_tokens(buy_events)
        print(f"找到 {len(zora_pairs)} 个与ZORA交易的Token")

        # Get token symbols from Codex filterTokens API
        if zora_pairs:
            print(f"获取Token详细信息...")
            base_token_addresses = [pair_info['base_token'] for pair_info in zora_pairs.values()]
            token_info_map = self.codex_api.filter_tokens(base_token_addresses)

            # Update pair_info with correct symbols
            for pair_address, pair_info in zora_pairs.items():
                base_token = pair_info['base_token'].lower()
                if base_token in token_info_map:
                    pair_info['base_symbol'] = token_info_map[base_token]['symbol']
                    pair_info['base_name'] = token_info_map[base_token]['name']
                    pair_info['holders'] = token_info_map[base_token].get('holders', 0)
                    pair_info['creator_address'] = token_info_map[base_token].get('creator_address')

        # Analyze each token sequentially with delays
        token_analyses = []

        print(f"分析 {len(zora_pairs)} 个Token...")

        # Process tokens one by one with delays
        pairs_list = list(zora_pairs.items())

        for i, (pair_address, pair_info) in enumerate(pairs_list, 1):
            symbol = pair_info.get('base_symbol') or pair_info['base_token'][:10]

            try:
                # Add delay between tokens (except for the first one)
                if i > 1:
                    time.sleep(0.3)  # 300ms delay between tokens

                # Analyze single token
                analysis = self._analyze_token_for_sniper(pair_address, pair_info, address)

                if analysis:
                    token_analyses.append(analysis)
                    print(f"  [{i}/{len(zora_pairs)}] ✓ {symbol}")
                else:
                    print(f"  [{i}/{len(zora_pairs)}] ✗ {symbol} - 无数据")

            except Exception as e:
                error_msg = str(e)
                if 'SSL' in error_msg or 'Connection' in error_msg:
                    print(f"  [{i}/{len(zora_pairs)}] ✗ {symbol} - 网络错误")
                else:
                    print(f"  [{i}/{len(zora_pairs)}] ✗ {symbol} - 错误: {error_msg[:50]}")

        # Calculate summary statistics
        tokens_with_early_entry = sum(
            1 for ta in token_analyses
            if ta.sniper_position is not None and ta.sniper_position <= 15
        )

        positions = [ta.sniper_position for ta in token_analyses if ta.sniper_position]
        avg_position = sum(positions) / len(positions) if positions else None

        return SniperAnalysisResult(
            sniper_address=address,
            analysis_timestamp=datetime.now().isoformat(),
            total_tokens_analyzed=len(token_analyses),
            zora_tokens_found=len(zora_pairs),
            tokens_with_early_entry=tokens_with_early_entry,
            average_entry_position=avg_position,
            token_analyses=token_analyses
        )

    def _extract_zora_base_tokens(self, events: List[TokenEvent]) -> Dict[str, Dict[str, str]]:
        """
        Extract unique base tokens that are traded with ZORA

        Returns dict: {pair_address: {base_token, quote_token, base_symbol}}
        """
        zora_pairs = {}

        for event in events:
            base_token, quote_token = get_base_token_from_pair(
                event.token0_address,
                event.token1_address,
                event.quote_token
            )

            # Check if quote token is ZORA
            if is_zora_token(quote_token):
                # Use pool address as key
                zora_pairs[event.address] = {
                    'pair_address': event.address,
                    'base_token': base_token,
                    'quote_token': quote_token,
                    'base_symbol': extract_token_symbol_from_address(base_token)
                }

        return zora_pairs


    def _analyze_token_for_sniper(self, pair_address: str, pair_info: Dict[str, str], sniper_address: str) -> Optional[TokenTradeAnalysis]:
        """
        Analyze a specific token for sniper activity

        Args:
            pair_address: Pair/Pool contract address
            pair_info: Dict with base_token, quote_token, base_symbol
            sniper_address: Sniper wallet address

        Returns:
            Token trade analysis or None
        """
        try:
            # Get earliest trades for the pair
            early_trades = self.codex_api.get_token_events(
                token_address=pair_address,  # Use pair address!
                limit=20,  # Get first 20 trades to ensure we have at least 15 buys
                direction="ASC"
            )

            if not early_trades:
                print(f"Token {pair_info.get('base_symbol') or pair_info['base_token'][:10]}... 未找到交易记录")
                return None

            # Filter and process buy trades
            buy_trades = []
            sniper_position = None
            sniper_trade_data = None

            for trade in early_trades:
                if trade.get('eventDisplayType', '').lower() == 'buy':
                    buy_trades.append(trade)

                    # Check if this is our sniper's trade
                    if trade.get('maker', '').lower() == sniper_address.lower():
                        if sniper_position is None:  # First occurrence
                            sniper_position = len(buy_trades)
                            sniper_trade_data = trade

                    # Stop after 20 buy trades
                    if len(buy_trades) >= 20:
                        break

            # Build analysis
            analysis = TokenTradeAnalysis(
                token_address=pair_info['base_token'],
                token_symbol=pair_info.get('base_symbol'),
                pair_address=pair_address,
                sniper_position=sniper_position,
                total_early_trades=len(buy_trades)
            )

            # Add sniper trade details if found
            if sniper_trade_data:
                analysis.sniper_buy_timestamp = sniper_trade_data.get('timestamp')
                analysis.sniper_tx_hash = sniper_trade_data.get('transactionHash')

                # Extract price data - CORRECTED!
                if 'data' in sniper_trade_data and sniper_trade_data['data']:
                    swap_data = sniper_trade_data['data']
                    # priceUsd = price per token
                    # amountNonLiquidityToken = amount of tokens bought
                    # priceUsdTotal = total USD spent
                    analysis.sniper_buy_price_per_token = self._safe_float(swap_data.get('priceUsd'))
                    analysis.sniper_buy_amount = self._safe_float(swap_data.get('amountNonLiquidityToken'))
                    analysis.sniper_buy_total_usd = self._safe_float(swap_data.get('priceUsdTotal'))

                    # Calculate market cap if we have price per token
                    if analysis.sniper_buy_price_per_token:
                        # Simplified MC calculation - would need total supply for accurate MC
                        analysis.sniper_buy_mc = analysis.sniper_buy_price_per_token * 1000000000  # Assuming 1B supply

            # Process all 20 early trades data for analysis
            for i, trade in enumerate(buy_trades[:20], 1):
                trade_info = {
                    'position': i,
                    'maker': trade.get('maker'),  # Keep full address of each buyer
                    'timestamp': trade.get('timestamp'),
                    'tx_hash': trade.get('transactionHash'),
                    'price_per_token': None,
                    'amount': None,
                    'total_usd': None,
                    'market_cap': None,
                    'is_sniper': trade.get('maker', '').lower() == sniper_address.lower()  # Flag sniper's trade
                }

                if 'data' in trade and trade['data']:
                    swap_data = trade['data']
                    trade_info['price_per_token'] = self._safe_float(swap_data.get('priceUsd'))
                    trade_info['amount'] = self._safe_float(swap_data.get('amountNonLiquidityToken'))
                    trade_info['total_usd'] = self._safe_float(swap_data.get('priceUsdTotal'))
                    # Simple MC calculation
                    if trade_info['price_per_token']:
                        trade_info['market_cap'] = trade_info['price_per_token'] * 1000000000

                analysis.early_trades_data.append(trade_info)

            # Fetch social data if we have a token symbol
            if analysis.token_symbol:
                self._enrich_with_social_data(analysis)

            return analysis

        except Exception as e:
            print(f"分析Token {token_address[:10]}... 时出错: {e}")
            return None

    def _enrich_with_social_data(self, analysis: TokenTradeAnalysis):
        """
        Enrich token analysis with social data from Zora and Wallchain

        Args:
            analysis: TokenTradeAnalysis to enrich
        """
        try:
            # Try to get Zora profile
            if analysis.token_symbol:
                profile = self.zora_api.get_profile_by_symbol(analysis.token_symbol.lower())

                if profile:
                    analysis.zora_profile_id = profile.profile_id
                    analysis.twitter_username = profile.twitter_username
                    analysis.farcaster_username = profile.farcaster_username
                    analysis.is_verified_creator = profile.is_verified
                    # TODO: Add follower count from profile if available

                    # Get Twitter score if username exists
                    if profile.twitter_username:
                        score_data = self.wallchain_api.get_twitter_score(profile.twitter_username)
                        if score_data:
                            analysis.twitter_score = score_data.score

        except Exception as e:
            print(f"获取社交数据时出错: {e}")

    @staticmethod
    def _safe_float(value: Any) -> Optional[float]:
        """Safely convert value to float"""
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None