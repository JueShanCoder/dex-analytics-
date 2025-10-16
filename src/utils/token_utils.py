"""
Token utility functions for analyzing DEX trading data
"""

from enum import Enum
from typing import Optional, Tuple


class QuoteToken(Enum):
    """Enum for quote token position"""
    TOKEN0 = "token0"
    TOKEN1 = "token1"


# Solana chain token addresses with priority
SOLANA_ADDRESS_PRIORITY = {
    # SOL - Highest priority
    "So11111111111111111111111111111111111111112": 0,
    # USDC
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": 1,
    # USDT
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": 2,
    # USD1
    "USD1ttGY1N17NEEHLmELoaybftRBUSErhqYiQzvEmuB": 3,
    # WETH on Solana
    "7vfCXTUXx5WJV5JADk17DUJ4ksgau7utNKj4b963voxs": 4,
    # WBTC
    "3NZ9JMVBmGAqocybic2c7LQCJScmgsAZ6vQqTDzcqmJh": 5,
}

# Base chain token addresses with priority
BASE_ADDRESS_PRIORITY = {
    # WETH on Base - Highest priority
    "0x4200000000000000000000000000000000000006": 0,
    # USDC on Base
    "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913": 1,
    # VIRTUAL
    "0x0b3e328455c4059eeb9e3f84b5543f74e24e7e1b": 2,
    # ZORA
    "0x1111111111166b7fe7bd91427724b487980afc69": 3,
}

# Common quote tokens for general detection
COMMON_QUOTE_TOKENS = {
    # Stablecoins
    "usdc", "usdt", "dai", "busd", "tusd", "usdp", "frax", "mim", "ust", "usd",
    # Wrapped native tokens
    "weth", "wbnb", "wmatic", "wavax", "wftm", "wsol", "eth", "bnb", "matic",
    # Other common quote tokens
    "wbtc", "btc", "virtual", "zora"
}


def get_quote_token_priority(address: Optional[str]) -> int:
    """
    Get priority for a token address (lower number = higher priority)

    Args:
        address: Token contract address

    Returns:
        Priority number (-1 if not a quote token)
    """
    if not address or not isinstance(address, str):
        return -1

    # Check Solana addresses (case sensitive)
    if address in SOLANA_ADDRESS_PRIORITY:
        return SOLANA_ADDRESS_PRIORITY[address]

    # Check Base addresses (case insensitive)
    lower_address = address.lower()
    for base_addr, priority in BASE_ADDRESS_PRIORITY.items():
        if base_addr.lower() == lower_address:
            # Base chain tokens offset by 100 (Solana tokens have higher priority)
            return priority + 100

    # Check if it's a common quote token by symbol (not provided here)
    # This would require additional context
    return -1


def is_common_quote_token(address: str) -> bool:
    """
    Check if address is a common quote token

    Args:
        address: Token contract address

    Returns:
        True if it's a common quote token
    """
    return get_quote_token_priority(address) != -1


def determine_real_quote_token(
    token0_address: str,
    token1_address: str,
    api_quote_token: str
) -> QuoteToken:
    """
    Determine the real quote token based on token addresses

    Args:
        token0_address: Address of token0
        token1_address: Address of token1
        api_quote_token: Quote token returned by API ("token0" or "token1")

    Returns:
        QuoteToken enum indicating which is the real quote token
    """
    # Get priorities for both tokens
    token0_priority = get_quote_token_priority(token0_address)
    token1_priority = get_quote_token_priority(token1_address)

    # If only one is a quote token, return that one
    if token0_priority != -1 and token1_priority == -1:
        return QuoteToken.TOKEN0
    if token1_priority != -1 and token0_priority == -1:
        return QuoteToken.TOKEN1

    # If both are quote tokens, return the one with higher priority (lower number)
    if token0_priority != -1 and token1_priority != -1:
        if token0_priority != token1_priority:
            return QuoteToken.TOKEN0 if token0_priority < token1_priority else QuoteToken.TOKEN1
        # If same priority, use API value
        return QuoteToken.TOKEN0 if api_quote_token == "token0" else QuoteToken.TOKEN1

    # Neither is a quote token, use API value
    return QuoteToken.TOKEN0 if api_quote_token == "token0" else QuoteToken.TOKEN1


def get_base_token_from_pair(
    token0_address: str,
    token1_address: str,
    api_quote_token: str
) -> Tuple[str, str]:
    """
    Determine base token and quote token from a trading pair

    Args:
        token0_address: Address of token0
        token1_address: Address of token1
        api_quote_token: Quote token returned by API

    Returns:
        Tuple of (base_token_address, quote_token_address)
    """
    real_quote = determine_real_quote_token(token0_address, token1_address, api_quote_token)

    if real_quote == QuoteToken.TOKEN0:
        return token1_address, token0_address  # base, quote
    else:
        return token0_address, token1_address  # base, quote


def is_zora_token(token_address: str) -> bool:
    """
    Check if a token is ZORA token

    Args:
        token_address: Token contract address

    Returns:
        True if it's ZORA token
    """
    if not token_address:
        return False

    zora_address = "0x1111111111166b7fe7bd91427724b487980afc69"
    return token_address.lower() == zora_address.lower()


def extract_token_symbol_from_address(address: str) -> Optional[str]:
    """
    Try to extract a readable token symbol from the address
    This is a placeholder - in production, you'd want to query the blockchain

    Args:
        address: Token contract address

    Returns:
        Token symbol if known, otherwise None
    """
    # Known token mappings
    known_tokens = {
        "0x1111111111166b7fe7bd91427724b487980afc69": "ZORA",
        "0x833589fcd6edb6e08f4c7c32d4f71b54bda02913": "USDC",
        "0x4200000000000000000000000000000000000006": "WETH",
        "0x0b3e328455c4059eeb9e3f84b5543f74e24e7e1b": "VIRTUAL",
    }

    return known_tokens.get(address.lower())