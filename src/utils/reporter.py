"""
Report generator for sniper analysis results
"""

import json
import pandas as pd
from typing import List, Dict, Any
from datetime import datetime
from pathlib import Path
from collections import OrderedDict
from tabulate import tabulate
from colorama import Fore, Style, init

from analyzers.sniper_analyzer import SniperAnalysisResult, TokenTradeAnalysis

# Initialize colorama for colored output
init(autoreset=True)


class Reporter:
    """Generate and display analysis reports"""

    def __init__(self, output_dir: str = "output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)

    def generate_report(self, results: List[SniperAnalysisResult], format: str = "all"):
        """
        Generate report in specified format(s)

        Args:
            results: List of analysis results
            format: Output format ("console", "json", "csv", "all")
        """
        if format in ["console", "all"]:
            self._print_console_report(results)

        if format in ["json", "all"]:
            self._save_json_report(results)

        if format in ["csv", "all"]:
            self._save_csv_report(results)

    def _print_console_report(self, results: List[SniperAnalysisResult]):
        """Print formatted report to console"""
        print("\n" + "=" * 80)
        print(f"{Fore.CYAN}🎯 狙击手分析报告{Style.RESET_ALL}")
        print("=" * 80)

        for result in results:
            self._print_sniper_summary(result)
            self._print_token_details(result)
            self._print_statistics(result)
            self.print_profit_analysis(result)

    def _print_sniper_summary(self, result: SniperAnalysisResult):
        """Print summary for a single sniper address"""
        print(f"\n{Fore.YELLOW}📍 狙击手地址:{Style.RESET_ALL} {result.sniper_address}")
        print(f"   分析时间: {result.analysis_timestamp}")
        print(f"   分析Token总数: {result.total_tokens_analyzed}")
        print(f"   ZORA Token数量: {result.zora_tokens_found}")
        print(f"   早期进入Token数: {result.tokens_with_early_entry}")

        if result.average_entry_position:
            color = Fore.GREEN if result.average_entry_position <= 3 else Fore.YELLOW
            print(f"   {color}平均买入位置: {result.average_entry_position:.2f}{Style.RESET_ALL}")

    def _print_token_details(self, result: SniperAnalysisResult):
        """Print detailed token analysis"""
        if not result.token_analyses:
            return

        print(f"\n{Fore.CYAN}📊 Token分析详情:{Style.RESET_ALL}")

        # First show full addresses
        print(f"\n{Fore.YELLOW}Token地址列表:{Style.RESET_ALL}")
        for ta in result.token_analyses[:10]:  # Show first 10
            print(f"  {ta.token_symbol or '未知'}: {ta.token_address}")

        # Prepare table data
        table_data = []
        for ta in result.token_analyses:
            position_str = str(ta.sniper_position) if ta.sniper_position else "未找到"
            if ta.sniper_position and ta.sniper_position <= 3:
                position_str = f"{Fore.GREEN}{position_str}{Style.RESET_ALL}"
            elif ta.sniper_position and ta.sniper_position <= 10:
                position_str = f"{Fore.YELLOW}{position_str}{Style.RESET_ALL}"

            # Show total USD spent instead of price per token
            total_usd_str = f"${ta.sniper_buy_total_usd:.2f}" if ta.sniper_buy_total_usd else "无"
            # Show price per token with scientific notation if needed
            price_per_token_str = f"${ta.sniper_buy_price_per_token:.6f}" if ta.sniper_buy_price_per_token else "无"
            # Show amount bought
            amount_str = f"{ta.sniper_buy_amount:.2f}" if ta.sniper_buy_amount else "无"

            twitter_str = f"@{ta.twitter_username}" if ta.twitter_username else "无"
            score_str = str(ta.twitter_score) if ta.twitter_score else "无"

            # Show full token address
            table_data.append([
                ta.token_symbol or "未知",
                position_str,
                price_per_token_str,
                total_usd_str,
                twitter_str,
                score_str,
                "✓" if ta.is_verified_creator else "✗"
            ])

        headers = ["符号", "位置", "单价(USD)", "总价值", "推特", "分数", "验证"]
        print(tabulate(table_data, headers=headers, tablefmt="grid"))

    def _print_statistics(self, result: SniperAnalysisResult):
        """Print analysis statistics"""
        if not result.token_analyses:
            return

        # Calculate statistics
        positions = [ta.sniper_position for ta in result.token_analyses if ta.sniper_position]

        if positions:
            first_positions = sum(1 for p in positions if p == 1)
            top3_positions = sum(1 for p in positions if p <= 3)
            top5_positions = sum(1 for p in positions if p <= 5)

            print(f"\n{Fore.CYAN}📈 交易统计:{Style.RESET_ALL}")
            print(f"   第1位买入次数: {first_positions} ({first_positions/len(positions)*100:.1f}%)")
            print(f"   前3位买入次数: {top3_positions} ({top3_positions/len(positions)*100:.1f}%)")
            print(f"   前5位买入次数: {top5_positions} ({top5_positions/len(positions)*100:.1f}%)")

        # Social statistics
        verified_count = sum(1 for ta in result.token_analyses if ta.is_verified_creator)
        twitter_count = sum(1 for ta in result.token_analyses if ta.twitter_username)

        if result.token_analyses:
            print(f"\n{Fore.CYAN}🌐 社交统计:{Style.RESET_ALL}")
            print(f"   已验证创建者: {verified_count} ({verified_count/len(result.token_analyses)*100:.1f}%)")
            print(f"   有推特账号: {twitter_count} ({twitter_count/len(result.token_analyses)*100:.1f}%)")

    def _save_json_report(self, results: List[SniperAnalysisResult]):
        """Save report as JSON"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = self.output_dir / f"sniper_analysis_{timestamp}.json"

        # Convert to dictionary
        data = []
        for result in results:
            result_dict = {
                'sniper_address': result.sniper_address,
                'analysis_timestamp': result.analysis_timestamp,
                'total_tokens_analyzed': result.total_tokens_analyzed,
                'zora_tokens_found': result.zora_tokens_found,
                'tokens_with_early_entry': result.tokens_with_early_entry,
                'average_entry_position': result.average_entry_position,
                'token_analyses': []
            }

            for ta in result.token_analyses:
                ta_dict = {
                    'token_address': ta.token_address,
                    'token_symbol': ta.token_symbol,
                    'pair_address': ta.pair_address,
                    'sniper_position': ta.sniper_position,
                    'sniper_buy_price_per_token': ta.sniper_buy_price_per_token,
                    'sniper_buy_amount': ta.sniper_buy_amount,
                    'sniper_buy_total_usd': ta.sniper_buy_total_usd,
                    'sniper_buy_mc': ta.sniper_buy_mc,
                    'sniper_buy_timestamp': ta.sniper_buy_timestamp,
                    'sniper_tx_hash': ta.sniper_tx_hash,
                    'total_early_trades': ta.total_early_trades,
                    'zora_profile_id': ta.zora_profile_id,
                    'twitter_username': ta.twitter_username,
                    'twitter_score': ta.twitter_score,
                    'farcaster_username': ta.farcaster_username,
                    'follower_count': ta.follower_count,
                    'is_verified_creator': ta.is_verified_creator,
                    'early_trades_data': ta.early_trades_data
                }
                result_dict['token_analyses'].append(ta_dict)

            data.append(result_dict)

        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)

        print(f"\n{Fore.GREEN}✅ JSON报告已保存至: {filename}{Style.RESET_ALL}")

    def _format_number(self, num: float) -> str:
        """Format number with K/M/B suffix"""
        if num is None:
            return ""

        if num >= 1_000_000_000:
            return f"{num/1_000_000_000:.2f}B"
        elif num >= 1_000_000:
            return f"{num/1_000_000:.2f}M"
        elif num >= 1_000:
            return f"{num/1_000:.2f}K"
        else:
            return f"{num:.2f}"

    def _format_price(self, price: float) -> str:
        """Format price avoiding scientific notation"""
        if price is None:
            return ""

        if price < 0.00001:
            # For very small prices, show more decimal places
            return f"{price:.10f}"
        elif price < 0.01:
            return f"{price:.8f}"
        elif price < 1:
            return f"{price:.6f}"
        else:
            return f"{price:.4f}"

    def _save_csv_report(self, results: List[SniperAnalysisResult]):
        """Save report as CSV - one file per token with all 20 trades"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Create a subdirectory for this analysis
        analysis_dir = self.output_dir / f"analysis_{timestamp}"
        analysis_dir.mkdir(exist_ok=True)

        # Track created files
        created_files = []
        sniper_address = results[0].sniper_address if results else ""

        for result in results:
            for ta in result.token_analyses:
                if not ta.early_trades_data:
                    continue

                # Create filename with token symbol and address
                safe_symbol = (ta.token_symbol or 'UNKNOWN').replace('/', '_').replace('\\', '_').replace(' ', '_')

                # Add exit status to filename if sniper fully exited
                if ta.sniper_fully_exited:
                    filename = analysis_dir / f"{safe_symbol}_{ta.token_address}_EXITED.csv"
                else:
                    filename = analysis_dir / f"{safe_symbol}_{ta.token_address}.csv"

                # Prepare data for this token
                token_trades = []

                for trade in ta.early_trades_data:
                    trade_row = {
                        'position': trade.get('position'),
                        'tradeType': trade.get('trade_type', ''),  # buy/sell
                        'maker': trade.get('maker'),  # Codex原始字段
                        'is_sniper': '✓' if trade.get('is_sniper', False) else '',
                        'timestamp': trade.get('timestamp'),
                        'transactionHash': trade.get('tx_hash'),  # Codex原始字段
                        'priceUsd': self._format_price(trade.get('price_per_token')),  # Codex原始字段：每token价格
                        'amountNonLiquidityToken': self._format_number(trade.get('amount')),  # Codex原始字段：token数量
                        'priceUsdTotal': f"${trade.get('total_usd', 0):.2f}" if trade.get('total_usd') else "",  # Codex原始字段：总价值USD
                        'circulatingSupply': self._format_number(trade.get('circulating_supply')),  # 动态流通量
                        'marketCap': self._format_number(trade.get('market_cap')),
                        'cumulativeLiquidity': f"${trade.get('cumulative_liquidity', 0):.2f}" if trade.get('cumulative_liquidity') else "",  # 累积流动性
                        'liquidityRatio': f"{trade.get('liquidity_ratio', 0)*100:.4f}%" if trade.get('liquidity_ratio') else ""  # 流动性比率
                    }

                    token_trades.append(trade_row)

                # Save to CSV
                if token_trades:
                    df = pd.DataFrame(token_trades)
                    df.to_csv(filename, index=False)

                    # Add exit status to tracking
                    if ta.sniper_fully_exited:
                        status = f"已退出@{ta.sniper_exit_position}"
                    else:
                        status = "仍持有"
                    created_files.append((filename, ta.token_symbol, len(token_trades), status))

        # Create summary analysis CSV for trading strategy
        self._create_strategy_summary(analysis_dir, results, sniper_address)

        if created_files:
            print(f"\n{Fore.GREEN}✅ 已生成 {len(created_files)} 个Token交易明细文件:{Style.RESET_ALL}")
            print(f"   📁 目录: {analysis_dir}")
            print(f"   🎯 狙击手: {sniper_address}")
            print(f"\n   文件列表:")
            for f, symbol, count, status in created_files:
                print(f"   📄 {f.name} ({count}条交易) - {status}")
            print(f"\n   每个文件包含该Token的前20笔买入交易明细")

    def _create_strategy_summary(self, analysis_dir: Path, results: List[SniperAnalysisResult], sniper_address: str):
        """Create a summary CSV with trading strategy insights"""
        if not results or not results[0].token_analyses:
            return

        summary_filename = analysis_dir / "trading_strategy_summary.csv"
        strategy_data = []

        for result in results:
            for ta in result.token_analyses:
                if not ta.early_trades_data:
                    continue

                # Separate buy and sell trades
                buy_trades = [t for t in ta.early_trades_data if t.get('trade_type') == 'buy'][:20]
                sell_trades = [t for t in ta.early_trades_data if t.get('trade_type') == 'sell']

                if not buy_trades:
                    continue

                # Calculate average buy sizes by position ranges
                def calc_avg_usd(trades_slice):
                    if not trades_slice:
                        return 0
                    total = sum(t.get('total_usd', 0) for t in trades_slice)
                    return total / len(trades_slice) if trades_slice else 0

                avg_1_5 = calc_avg_usd(buy_trades[:5])
                avg_6_10 = calc_avg_usd(buy_trades[5:10])
                avg_11_15 = calc_avg_usd(buy_trades[10:15])
                avg_16_20 = calc_avg_usd(buy_trades[15:20])

                # Calculate price and market cap progression for each position
                first_price = buy_trades[0].get('price_per_token', 0) if buy_trades else 0
                first_mc = buy_trades[0].get('market_cap', 0) if buy_trades else 0

                # Build price and MC change strings for all positions (1-20)
                price_changes = []
                mc_changes = []

                for i in range(20):
                    if i < len(buy_trades):
                        trade = buy_trades[i]
                        price = trade.get('price_per_token', 0)
                        mc = trade.get('market_cap', 0)

                        if first_price > 0 and price > 0:
                            price_change = ((price - first_price) / first_price) * 100
                            price_changes.append(f"{price_change:.1f}%")
                        else:
                            price_changes.append("N/A")

                        if first_mc > 0 and mc > 0:
                            mc_change = ((mc - first_mc) / first_mc) * 100
                            mc_changes.append(f"{mc_change:.1f}%")
                        else:
                            mc_changes.append("N/A")
                    else:
                        price_changes.append("N/A")
                        mc_changes.append("N/A")

                # Join all changes into single strings
                price_changes_str = ",".join(price_changes)
                mc_changes_str = ",".join(mc_changes)

                # Determine optimal buy amount based on data
                median_buy = sorted([t.get('total_usd', 0) for t in buy_trades[:10]])[len(buy_trades[:10])//2] if buy_trades[:10] else 50

                # Strategy recommendations
                if ta.sniper_position and ta.sniper_position <= 5:
                    position_quality = "优秀"
                elif ta.sniper_position and ta.sniper_position <= 10:
                    position_quality = "良好"
                else:
                    position_quality = "一般"

                # Calculate expected profit at position 10 for reference
                expected_profit = 0
                if len(buy_trades) > 9 and first_price > 0:
                    tenth_price = buy_trades[9].get('price_per_token', 0)
                    if tenth_price > 0:
                        expected_profit = ((tenth_price - first_price) / first_price) * 100

                # 使用OrderedDict并预定义所有字段来保证顺序
                strategy_row = OrderedDict([
                    # 1. Token基础信息
                    ('token_symbol', ta.token_symbol or 'UNKNOWN'),
                    ('token_address', ta.token_address),

                    # 2. 狙击手信息
                    ('sniper_position', ta.sniper_position or 'N/A'),
                    ('sniper_buy_usd', f"${ta.sniper_buy_total_usd:.2f}" if ta.sniper_buy_total_usd else "N/A"),
                    ('sniper_exit_status', "已退出" if ta.sniper_fully_exited else "仍持有"),
                    ('position_quality', position_quality),

                    # 3. 社交媒体数据 - 全部放在一起
                    ('is_verified_creator', "是" if ta.is_verified_creator else "否"),
                    ('twitter_username', ta.twitter_username or ''),
                    ('twitter_followers', ta.twitter_follower_count if ta.twitter_follower_count else ''),
                    ('twitter_score', ta.twitter_score if ta.twitter_score is not None else ''),
                    ('farcaster_username', ta.farcaster_username or ''),
                    ('farcaster_followers', ta.farcaster_follower_count if ta.farcaster_follower_count else ''),
                    ('instagram_username', ta.instagram_username or ''),
                    ('instagram_followers', ta.instagram_follower_count if ta.instagram_follower_count else ''),
                    ('tiktok_username', ta.tiktok_username or ''),
                    ('tiktok_followers', ta.tiktok_follower_count if ta.tiktok_follower_count else ''),
                    ('total_followers', ta.follower_count if ta.follower_count else ''),

                    # 4. 交易分析数据
                    ('avg_buy_1-5', f"${avg_1_5:.2f}"),
                    ('avg_buy_6-10', f"${avg_6_10:.2f}"),
                    ('avg_buy_11-15', f"${avg_11_15:.2f}"),
                    ('avg_buy_16-20', f"${avg_16_20:.2f}"),
                    ('price_changes_1-20', price_changes_str),
                    ('mc_changes_1-20', mc_changes_str),
                    ('total_buy_trades', len(buy_trades)),
                    ('total_sell_trades', len(sell_trades)),
                    ('median_buy_amount', f"${median_buy:.2f}"),
                    ('suggested_buy_amount', f"${median_buy * 1.5:.2f}"),
                    ('expected_profit_if_top5', f"{expected_profit:.1f}%"),
                ])
                strategy_data.append(strategy_row)

        if strategy_data:
            df = pd.DataFrame(strategy_data)
            df.to_csv(summary_filename, index=False)
            print(f"\n{Fore.CYAN}📊 交易策略汇总分析已生成:{Style.RESET_ALL}")
            print(f"   📄 {summary_filename.name}")
            print(f"\n   该文件包含:")
            print(f"   • 狙击手进场位置质量评估")
            print(f"   • 社交媒体数据（Twitter/Farcaster用户名、粉丝数、评分）")
            print(f"   • 不同位置的平均买入金额")
            print(f"   • 价格变化趋势（每个位置的涨幅）")
            print(f"   • 建议买入金额（基于历史数据）")
            print(f"   • 预期利润空间")

    def print_profit_analysis(self, result: SniperAnalysisResult):
        """
        Print profit analysis showing how much later buyers paid
        """
        print(f"\n{Fore.CYAN}💰 利润空间分析（狙击手买入后的市值变化）:{Style.RESET_ALL}")
        print("=" * 100)

        for ta in result.token_analyses[:5]:  # Show top 5 for brevity
            if not ta.early_trades_data or not ta.sniper_position:
                continue

            print(f"\n{Fore.YELLOW}Token: {ta.token_symbol or ta.token_address}{Style.RESET_ALL}")
            print(f"狙击手位置: 第{ta.sniper_position}位, 买入价: ${ta.sniper_buy_total_usd:.2f}")

            # Analyze trades after sniper
            trades_after = [t for t in ta.early_trades_data if t['position'] > ta.sniper_position]
            if trades_after:
                print(f"\n后续买入者（第{ta.sniper_position+1}-15位）:")
                table_data = []

                for trade in trades_after[:10]:  # Show up to 10 trades after
                    if trade['market_cap'] and ta.sniper_buy_mc:
                        profit_pct = ((trade['market_cap'] - ta.sniper_buy_mc) / ta.sniper_buy_mc) * 100
                        profit_str = f"{Fore.GREEN}+{profit_pct:.1f}%{Style.RESET_ALL}" if profit_pct > 0 else f"{Fore.RED}{profit_pct:.1f}%{Style.RESET_ALL}"
                    else:
                        profit_str = "N/A"

                    table_data.append([
                        f"第{trade['position']}位",
                        f"${trade['total_usd']:.2f}" if trade['total_usd'] else "N/A",
                        f"${trade['market_cap']:.0f}" if trade['market_cap'] else "N/A",
                        profit_str
                    ])

                headers = ["位置", "买入金额", "市值", "相对狙击手涨幅"]
                print(tabulate(table_data, headers=headers, tablefmt="simple"))

    def print_early_buyers_detail(self, result: SniperAnalysisResult):
        """
        Print detailed analysis of early buyers for decision support
        """
        print(f"\n{Fore.CYAN}📋 早期买入者详细分析（前15位）:{Style.RESET_ALL}")
        print("=" * 120)

        # Show top 3 tokens with most data
        for ta in result.token_analyses[:3]:
            if not ta.early_trades_data:
                continue

            print(f"\n{Fore.YELLOW}Token: {ta.token_symbol or '未知'} ({ta.token_address}){Style.RESET_ALL}")

            table_data = []
            sniper_mc = None

            for trade in ta.early_trades_data[:15]:
                position = trade['position']
                is_sniper = trade.get('is_sniper', False)

                # Format position
                if is_sniper:
                    position_str = f"{Fore.GREEN}→ {position}{Style.RESET_ALL}"
                    sniper_mc = trade.get('market_cap', 0)
                else:
                    position_str = f"  {position}"

                # Calculate profit potential
                profit_str = ""
                if sniper_mc and trade.get('market_cap') and position > ta.sniper_position:
                    profit_pct = ((trade['market_cap'] - sniper_mc) / sniper_mc) * 100
                    if profit_pct > 0:
                        profit_str = f"{Fore.GREEN}+{profit_pct:.1f}%{Style.RESET_ALL}"
                    else:
                        profit_str = f"{Fore.RED}{profit_pct:.1f}%{Style.RESET_ALL}"

                table_data.append([
                    position_str,
                    trade['maker'][:8] + "..." + trade['maker'][-4:] if trade['maker'] else "N/A",
                    f"${trade['total_usd']:.2f}" if trade['total_usd'] else "N/A",
                    f"{trade['amount']:.0f}" if trade['amount'] else "N/A",
                    f"${trade['price_per_token']:.8f}" if trade['price_per_token'] else "N/A",
                    f"${trade['market_cap']:.0f}" if trade['market_cap'] else "N/A",
                    profit_str
                ])

            headers = ["位置", "买家地址", "投入USD", "数量", "单价", "市值", "涨幅"]
            print(tabulate(table_data, headers=headers, tablefmt="simple"))

            # Summary for this token
            if ta.sniper_position:
                trades_after = [t for t in ta.early_trades_data if t['position'] > ta.sniper_position]
                if trades_after:
                    avg_mc_after = sum(t.get('market_cap', 0) for t in trades_after) / len(trades_after)
                    if sniper_mc and avg_mc_after:
                        avg_profit = ((avg_mc_after - sniper_mc) / sniper_mc) * 100
                        print(f"\n  💡 狙击手后平均涨幅: {Fore.GREEN}+{avg_profit:.1f}%{Style.RESET_ALL}")
                        print(f"  💡 建议: 如果能在第{ta.sniper_position}位买入，后续买家平均支付高{avg_profit:.1f}%的价格")

    def print_early_trades_comparison(self, result: SniperAnalysisResult, token_index: int = 0):
        """
        Print comparison of early trades for a specific token

        Args:
            result: Analysis result
            token_index: Index of token to display
        """
        if token_index >= len(result.token_analyses):
            print("Token索引超出范围")
            return

        ta = result.token_analyses[token_index]

        print(f"\n{Fore.CYAN}🔍 {ta.token_symbol or ta.token_address[:10]}... 的早期交易分析{Style.RESET_ALL}")
        print("=" * 80)

        # Prepare table data
        table_data = []
        for trade in ta.early_trades_data[:15]:
            is_sniper = trade.get('is_sniper', False)
            position_str = str(trade['position'])

            if is_sniper:
                position_str = f"{Fore.GREEN}→ {position_str}{Style.RESET_ALL}"
                maker_str = f"{Fore.GREEN}{trade['maker'][:10]}...{Style.RESET_ALL}"
            else:
                maker_str = trade['maker'][:10] + "..." if trade['maker'] else "N/A"

            price_str = f"${trade['total_usd']:.2f}" if trade['total_usd'] else "N/A"
            mc_str = f"${trade['market_cap']:.2f}" if trade['market_cap'] else "N/A"

            table_data.append([
                position_str,
                maker_str,
                price_str,
                mc_str,
                datetime.fromtimestamp(trade['timestamp']).strftime("%Y-%m-%d %H:%M:%S") if trade['timestamp'] else "无"
            ])

        headers = ["位置", "买家", "投入USD", "市值", "时间"]
        print(tabulate(table_data, headers=headers, tablefmt="grid"))