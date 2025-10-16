"""
Report generator for sniper analysis results
"""

import json
import pandas as pd
from typing import List, Dict, Any
from datetime import datetime
from pathlib import Path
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
                filename = analysis_dir / f"{safe_symbol}_{ta.token_address}.csv"

                # Prepare data for this token - include ALL 20 trades
                token_trades = []

                for trade in ta.early_trades_data:
                    trade_row = {
                        'position': trade.get('position'),
                        'buyer_address': trade.get('maker'),
                        'is_sniper': '✓' if trade.get('is_sniper', False) else '',
                        'timestamp': trade.get('timestamp'),
                        'tx_hash': trade.get('tx_hash'),
                        'price_per_token_usd': trade.get('price_per_token'),
                        'token_amount': trade.get('amount'),
                        'total_usd': trade.get('total_usd'),
                        'market_cap': trade.get('market_cap'),
                        'price_change_from_first_pct': None,
                        'price_change_from_sniper_pct': None
                    }

                    # Calculate price change from first buyer
                    if ta.early_trades_data and ta.early_trades_data[0].get('price_per_token'):
                        first_price = ta.early_trades_data[0].get('price_per_token')
                        if trade.get('price_per_token') and first_price > 0:
                            price_diff_first = trade.get('price_per_token') - first_price
                            trade_row['price_change_from_first_pct'] = (price_diff_first / first_price) * 100

                    # Calculate price change from sniper's entry
                    if ta.sniper_buy_price_per_token and ta.sniper_buy_price_per_token > 0:
                        if trade.get('price_per_token'):
                            price_diff = trade.get('price_per_token') - ta.sniper_buy_price_per_token
                            trade_row['price_change_from_sniper_pct'] = (price_diff / ta.sniper_buy_price_per_token) * 100

                    token_trades.append(trade_row)

                # Save to CSV
                if token_trades:
                    df = pd.DataFrame(token_trades)
                    df.to_csv(filename, index=False)
                    created_files.append((filename, ta.token_symbol, len(token_trades)))

        if created_files:
            print(f"\n{Fore.GREEN}✅ 已生成 {len(created_files)} 个Token交易明细文件:{Style.RESET_ALL}")
            print(f"   📁 目录: {analysis_dir}")
            print(f"   🎯 狙击手: {sniper_address}")
            print(f"\n   文件列表:")
            for f, symbol, count in created_files:
                print(f"   📄 {f.name} ({count}条交易)")
            print(f"\n   每个文件包含该Token的前20笔买入交易明细")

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