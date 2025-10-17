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

    # Sniper exit tracking
    sniper_fully_exited: bool = False
    sniper_exit_position: Optional[int] = None
    sniper_total_bought: Optional[float] = None
    sniper_total_sold: Optional[float] = None

    # Social data
    zora_profile_id: Optional[str] = None
    twitter_username: Optional[str] = None
    twitter_follower_count: Optional[int] = None
    twitter_score: Optional[int] = None
    farcaster_username: Optional[str] = None
    farcaster_follower_count: Optional[int] = None
    tiktok_username: Optional[str] = None
    tiktok_follower_count: Optional[int] = None
    instagram_username: Optional[str] = None
    instagram_follower_count: Optional[int] = None
    follower_count: Optional[int] = None  # Total followers across all platforms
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
                limit=100,  # Get more trades to ensure we have at least 20 buys
                direction="ASC"
            )

            if not early_trades:
                print(f"Token {pair_info.get('base_symbol') or pair_info['base_token'][:10]}... 未找到交易记录")
                return None

            # Process trades to track sniper's full cycle
            all_trades_for_analysis = []
            buy_trades_collected = []
            sniper_trades = []
            sniper_first_buy_position = None
            sniper_trade_data = None
            sniper_total_bought = 0  # Track sniper's total tokens bought
            sniper_total_sold = 0    # Track sniper's total tokens sold
            sniper_fully_exited = False
            sniper_exit_trade = None

            for trade in early_trades:
                trade_type = trade.get('eventDisplayType', '').lower()
                is_sniper_trade = trade.get('maker', '').lower() == sniper_address.lower()

                # Track buy trades specifically
                if trade_type == 'buy':
                    buy_trades_collected.append(trade)
                    all_trades_for_analysis.append(trade)

                    # Check if this is our sniper's buy
                    if is_sniper_trade:
                        if sniper_first_buy_position is None:  # First buy occurrence
                            sniper_first_buy_position = len(buy_trades_collected)
                            sniper_trade_data = trade
                        sniper_trades.append(trade)

                        # Track sniper's bought amount
                        if 'data' in trade and trade['data']:
                            amount = self._safe_float(trade['data'].get('amountNonLiquidityToken'))
                            if amount:
                                sniper_total_bought += amount
                else:
                    # Also include sells for complete picture
                    all_trades_for_analysis.append(trade)

                    # Check if this is sniper's sell
                    if is_sniper_trade and trade_type == 'sell':
                        if 'data' in trade and trade['data']:
                            amount = self._safe_float(trade['data'].get('amountNonLiquidityToken'))
                            if amount:
                                sniper_total_sold += amount

                                # Check if sniper has fully exited
                                if sniper_total_sold >= sniper_total_bought * 0.95:  # 95% sold = fully exited
                                    sniper_fully_exited = True
                                    sniper_exit_trade = trade
                                    # Continue for a few more trades to show impact
                                    # But mark this as the exit point

                # Stopping conditions:
                # 1. If sniper fully exited, include 5 more trades after exit to show impact
                # 2. Otherwise, stop when we have 20 buy trades
                if sniper_fully_exited:
                    trades_after_exit = len([t for t in all_trades_for_analysis if all_trades_for_analysis.index(t) > all_trades_for_analysis.index(sniper_exit_trade)])
                    if trades_after_exit >= 5:
                        break
                elif len(buy_trades_collected) >= 20:
                    break

            # Build analysis
            analysis = TokenTradeAnalysis(
                token_address=pair_info['base_token'],
                token_symbol=pair_info.get('base_symbol'),
                pair_address=pair_address,
                sniper_position=sniper_first_buy_position,
                total_early_trades=len(all_trades_for_analysis),
                sniper_fully_exited=sniper_fully_exited,
                sniper_total_bought=sniper_total_bought,
                sniper_total_sold=sniper_total_sold
            )

            # Find exit position if sniper fully exited
            if sniper_fully_exited and sniper_exit_trade:
                for i, trade in enumerate(all_trades_for_analysis, 1):
                    if trade == sniper_exit_trade:
                        analysis.sniper_exit_position = i
                        break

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
                        # Zora Creator Token: 5亿流通量
                        analysis.sniper_buy_mc = analysis.sniper_buy_price_per_token * 1000000000  # 5亿流通量

            # Process all 20 early trades data for analysis with Zora economics
            cumulative_liquidity = 0  # Track liquidity accumulation
            cumulative_volume = 0  # Track total volume
            buy_volume = 0  # Track buy volume
            sell_volume = 0  # Track sell volume
            buy_count_total = 0
            sell_count = 0
            cumulative_token_bought = 0  # Track cumulative tokens bought for supply estimation
            cumulative_token_sold = 0  # Track cumulative tokens sold

            for i, trade in enumerate(all_trades_for_analysis, 1):
                trade_type = trade.get('eventDisplayType', '').lower()

                trade_info = {
                    'position': i,
                    'maker': trade.get('maker'),  # Keep full address
                    'timestamp': trade.get('timestamp'),
                    'tx_hash': trade.get('transactionHash'),
                    'trade_type': trade_type,  # buy or sell
                    'price_per_token': None,
                    'amount': None,
                    'total_usd': None,
                    'market_cap': None,
                    'cumulative_liquidity': None,
                    'cumulative_volume': None,
                    'cumulative_buy_volume': None,
                    'cumulative_sell_volume': None,
                    'buy_sell_ratio': None,  # Buy volume / Sell volume
                    'liquidity_ratio': None,
                    'is_sniper': trade.get('maker', '').lower() == sniper_address.lower()  # Flag sniper's trade
                }

                if 'data' in trade and trade['data']:
                    swap_data = trade['data']
                    price_usd = self._safe_float(swap_data.get('priceUsd'))
                    amount = self._safe_float(swap_data.get('amountNonLiquidityToken'))
                    total_usd = self._safe_float(swap_data.get('priceUsdTotal'))

                    trade_info['price_per_token'] = price_usd
                    trade_info['amount'] = amount
                    trade_info['total_usd'] = total_usd

                    # Calculate cumulative metrics
                    if total_usd:
                        # Add LP fee (0.2% of trade) to cumulative liquidity
                        lp_fee = total_usd * 0.002
                        cumulative_liquidity += lp_fee
                        cumulative_volume += total_usd

                        # Track buy/sell volumes and token amounts separately
                        if trade_type == 'buy':
                            buy_volume += total_usd
                            buy_count_total += 1
                            if amount:
                                cumulative_token_bought += amount
                        elif trade_type == 'sell':
                            sell_volume += total_usd
                            sell_count += 1
                            if amount:
                                cumulative_token_sold += amount

                        trade_info['cumulative_liquidity'] = cumulative_liquidity
                        trade_info['cumulative_volume'] = cumulative_volume
                        trade_info['cumulative_buy_volume'] = buy_volume
                        trade_info['cumulative_sell_volume'] = sell_volume

                        # Calculate buy/sell ratio
                        if sell_volume > 0:
                            trade_info['buy_sell_ratio'] = buy_volume / sell_volume
                        elif buy_volume > 0:
                            trade_info['buy_sell_ratio'] = float('inf')  # Only buys, no sells

                    # Calculate market cap based on Zora Creator Token model
                    if price_usd:
                        # Zora Creator Tokens specification:
                        # - Total Supply: 1B (1,000,000,000) - fixed
                        # - Circulating Supply: 500M (500,000,000) - fixed, tradeable on market
                        # - Non-circulating: 500M (likely reserved for team/incentives)
                        #
                        # This is a fixed supply model, not dynamic minting/burning
                        # Market cap = price × 500M (always)
                        circulating_supply = 1000000000  # 5亿固定流通量

                        # Market cap = price × circulating supply
                        trade_info['market_cap'] = price_usd * circulating_supply
                        trade_info['circulating_supply'] = circulating_supply

                        # Calculate liquidity ratio if we have market cap
                        if trade_info['market_cap'] and cumulative_liquidity > 0:
                            trade_info['liquidity_ratio'] = cumulative_liquidity / trade_info['market_cap']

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
                    analysis.is_verified_creator = profile.is_verified

                    # Add social accounts - only those with values
                    if profile.twitter_username:
                        analysis.twitter_username = profile.twitter_username
                        analysis.twitter_follower_count = profile.twitter_follower_count

                    if profile.farcaster_username:
                        analysis.farcaster_username = profile.farcaster_username
                        analysis.farcaster_follower_count = profile.farcaster_follower_count

                    if profile.tiktok_username:
                        analysis.tiktok_username = profile.tiktok_username
                        analysis.tiktok_follower_count = profile.tiktok_follower_count

                    if profile.instagram_username:
                        analysis.instagram_username = profile.instagram_username
                        analysis.instagram_follower_count = profile.instagram_follower_count

                    # Calculate total follower count across all platforms
                    total_followers = 0
                    if profile.twitter_follower_count:
                        total_followers += profile.twitter_follower_count
                    if profile.farcaster_follower_count:
                        total_followers += profile.farcaster_follower_count
                    if profile.tiktok_follower_count:
                        total_followers += profile.tiktok_follower_count
                    if profile.instagram_follower_count:
                        total_followers += profile.instagram_follower_count

                    if total_followers > 0:
                        analysis.follower_count = total_followers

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