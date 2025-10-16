"""
Main module for Sniper Analysis Tool
Analyze sniper addresses for Zora Creator Token trading patterns
"""

import argparse
import sys
from pathlib import Path
from typing import List
from colorama import Fore, Style, init

# Add src directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from analyzers.sniper_analyzer import SniperAnalyzer
from utils.reporter import Reporter

# Initialize colorama
init(autoreset=True)


def print_banner():
    """Print application banner"""
    banner = f"""
{Fore.CYAN}╔═══════════════════════════════════════════════════════════════════╗
║                                                                   ║
║         🎯 ZORA CREATOR TOKEN 狙击手分析工具 🎯                  ║
║                                                                   ║
║          分析 Zora Creator Token 的交易模式                      ║
║          和狙击手行为数据                                        ║
║                                                                   ║
╚═══════════════════════════════════════════════════════════════════╝{Style.RESET_ALL}
    """
    print(banner)


def validate_address(address: str) -> str:
    """
    Validate Ethereum/Base address format

    Args:
        address: Address to validate

    Returns:
        Validated address

    Raises:
        ValueError: If address is invalid
    """
    # Basic validation - check if it starts with 0x and has 40 hex characters
    if not address.startswith('0x') or len(address) != 42:
        raise ValueError(f"无效的地址格式: {address}")

    try:
        # Check if it's valid hex
        int(address, 16)
    except ValueError:
        raise ValueError(f"无效的十六进制地址: {address}")

    return address.lower()


def parse_addresses(address_input: str) -> List[str]:
    """
    Parse address input (single or comma-separated)

    Args:
        address_input: Single address or comma-separated addresses

    Returns:
        List of validated addresses
    """
    addresses = []

    # Split by comma and clean up
    raw_addresses = [addr.strip() for addr in address_input.split(',')]

    for addr in raw_addresses:
        if addr:  # Skip empty strings
            try:
                validated = validate_address(addr)
                addresses.append(validated)
            except ValueError as e:
                print(f"{Fore.RED}错误: {e}{Style.RESET_ALL}")
                sys.exit(1)

    return addresses


def main():
    """Main entry point for the application"""
    print_banner()

    # Set up command line arguments
    parser = argparse.ArgumentParser(
        description='分析 Zora Creator Token 狙击手地址的交易模式'
    )
    parser.add_argument(
        'addresses',
        type=str,
        help='单个地址或逗号分隔的多个地址'
    )
    parser.add_argument(
        '--format',
        type=str,
        choices=['console', 'json', 'csv', 'all'],
        default='console',
        help='输出格式 (默认: console)'
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        default='output',
        help='报告输出目录 (默认: output)'
    )
    parser.add_argument(
        '--limit',
        type=int,
        default=200,
        help='每个地址分析的交易数量 (默认: 200)'
    )

    args = parser.parse_args()

    # Parse and validate addresses
    print(f"{Fore.YELLOW}正在解析地址...{Style.RESET_ALL}")
    addresses = parse_addresses(args.addresses)

    if not addresses:
        print(f"{Fore.RED}未提供有效地址{Style.RESET_ALL}")
        sys.exit(1)

    print(f"{Fore.GREEN}找到 {len(addresses)} 个地址待分析{Style.RESET_ALL}")

    # Initialize analyzer
    print(f"\n{Fore.YELLOW}正在初始化分析器...{Style.RESET_ALL}")
    analyzer = SniperAnalyzer()

    # Analyze addresses
    print(f"{Fore.YELLOW}开始分析...{Style.RESET_ALL}")
    print("根据交易数量，可能需要几分钟时间...")

    try:
        results = analyzer.analyze_addresses(addresses)

        # Generate reports
        print(f"\n{Fore.YELLOW}正在生成报告...{Style.RESET_ALL}")
        reporter = Reporter(output_dir=args.output_dir)
        reporter.generate_report(results, format=args.format)

        print(f"\n{Fore.GREEN}✅ 分析完成！{Style.RESET_ALL}")

    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}用户中断分析{Style.RESET_ALL}")
        sys.exit(0)
    except Exception as e:
        print(f"\n{Fore.RED}分析过程中出错: {e}{Style.RESET_ALL}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()