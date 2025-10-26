"""
Test script for fundamental_data_tools.py

This script tests all the fundamental data tools to verify they work correctly
with the Alpha Vantage API.
"""

import os
import sys
from datetime import datetime

# Add the parent directory to the path so we can import the tools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from tools.fundamental_data_tools import (
    get_fundamentals,
    get_balance_sheet,
    get_cashflow,
    get_income_statement,
    get_earnings_history,
    get_earnings_calendar,
    get_earnings_estimates,
    get_dividends,
    get_splits
)


def print_section(title):
    """Print a formatted section header"""
    print("\n" + "=" * 80)
    print(f" {title}")
    print("=" * 80 + "\n")


def test_get_fundamentals():
    """Test get_fundamentals tool"""
    print_section("Testing get_fundamentals")
    try:
        ticker = "AAPL"
        curr_date = "2024-01-15"
        result = get_fundamentals.invoke({"ticker": ticker, "curr_date": curr_date})
        print(f"✓ get_fundamentals({ticker}, {curr_date}) succeeded")
        print(f"Response length: {len(result)} characters")
        print(f"First 500 chars:\n{result[:500]}")
        return True
    except Exception as e:
        print(f"✗ get_fundamentals failed: {e}")
        return False


def test_get_balance_sheet():
    """Test get_balance_sheet tool"""
    print_section("Testing get_balance_sheet")
    try:
        ticker = "AAPL"
        freq = "quarterly"
        curr_date = "2024-01-15"
        result = get_balance_sheet.invoke({
            "ticker": ticker,
            "freq": freq,
            "curr_date": curr_date
        })
        print(f"✓ get_balance_sheet({ticker}, {freq}) succeeded")
        print(f"Response length: {len(result)} characters")
        print(f"First 500 chars:\n{result[:500]}")
        return True
    except Exception as e:
        print(f"✗ get_balance_sheet failed: {e}")
        return False


def test_get_cashflow():
    """Test get_cashflow tool"""
    print_section("Testing get_cashflow")
    try:
        ticker = "AAPL"
        freq = "quarterly"
        curr_date = "2024-01-15"
        result = get_cashflow.invoke({
            "ticker": ticker,
            "freq": freq,
            "curr_date": curr_date
        })
        print(f"✓ get_cashflow({ticker}, {freq}) succeeded")
        print(f"Response length: {len(result)} characters")
        print(f"First 500 chars:\n{result[:500]}")
        return True
    except Exception as e:
        print(f"✗ get_cashflow failed: {e}")
        return False


def test_get_income_statement():
    """Test get_income_statement tool"""
    print_section("Testing get_income_statement")
    try:
        ticker = "AAPL"
        freq = "quarterly"
        curr_date = "2024-01-15"
        result = get_income_statement.invoke({
            "ticker": ticker,
            "freq": freq,
            "curr_date": curr_date
        })
        print(f"✓ get_income_statement({ticker}, {freq}) succeeded")
        print(f"Response length: {len(result)} characters")
        print(f"First 500 chars:\n{result[:500]}")
        return True
    except Exception as e:
        print(f"✗ get_income_statement failed: {e}")
        return False


def test_get_earnings_history():
    """Test get_earnings_history function"""
    print_section("Testing get_earnings_history")
    try:
        ticker = "AAPL"
        freq = "quarterly"
        curr_date = "2024-01-15"
        result = get_earnings_history(ticker=ticker, freq=freq, curr_date=curr_date)
        print(f"✓ get_earnings_history({ticker}, {freq}) succeeded")
        print(f"Response length: {len(result)} characters")
        print(f"First 500 chars:\n{result[:500]}")
        return True
    except Exception as e:
        print(f"✗ get_earnings_history failed: {e}")
        return False


def test_get_earnings_calendar():
    """Test get_earnings_calendar function"""
    print_section("Testing get_earnings_calendar")
    try:
        ticker = "AAPL"
        freq = "quarterly"
        curr_date = "2024-01-15"
        result = get_earnings_calendar(ticker=ticker, freq=freq, curr_date=curr_date)
        print(f"✓ get_earnings_calendar({ticker}, {freq}) succeeded")
        print(f"Response length: {len(result)} characters")
        print(f"First 500 chars:\n{result[:500]}")
        return True
    except Exception as e:
        print(f"✗ get_earnings_calendar failed: {e}")
        return False


def test_get_earnings_estimates():
    """Test get_earnings_estimates function"""
    print_section("Testing get_earnings_estimates")
    try:
        ticker = "AAPL"
        freq = "quarterly"
        curr_date = "2024-01-15"
        result = get_earnings_estimates(ticker=ticker, freq=freq, curr_date=curr_date)
        print(f"✓ get_earnings_estimates({ticker}, {freq}) succeeded")
        print(f"Response length: {len(result)} characters")
        print(f"First 500 chars:\n{result[:500]}")
        return True
    except Exception as e:
        print(f"✗ get_earnings_estimates failed: {e}")
        return False


def test_get_dividends():
    """Test get_dividends function"""
    print_section("Testing get_dividends")
    try:
        ticker = "AAPL"
        freq = "quarterly"
        curr_date = "2024-01-15"
        result = get_dividends(ticker=ticker, freq=freq, curr_date=curr_date)
        print(f"✓ get_dividends({ticker}, {freq}) succeeded")
        print(f"Response length: {len(result)} characters")
        print(f"First 500 chars:\n{result[:500]}")
        return True
    except Exception as e:
        print(f"✗ get_dividends failed: {e}")
        return False


def test_get_splits():
    """Test get_splits function"""
    print_section("Testing get_splits")
    try:
        ticker = "AAPL"
        freq = "quarterly"
        curr_date = "2024-01-15"
        result = get_splits(ticker=ticker, freq=freq, curr_date=curr_date)
        print(f"✓ get_splits({ticker}, {freq}) succeeded")
        print(f"Response length: {len(result)} characters")
        print(f"First 500 chars:\n{result[:500]}")
        return True
    except Exception as e:
        print(f"✗ get_splits failed: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "=" * 80)
    print(" FUNDAMENTAL DATA TOOLS TEST SUITE")
    print("=" * 80)
    print(f"\nTest started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Check for API key
    api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
    if not api_key:
        print("\n⚠️  WARNING: ALPHA_VANTAGE_API_KEY environment variable is not set!")
        print("Please set it before running the tests:")
        print("export ALPHA_VANTAGE_API_KEY='your_api_key_here'")
        return
    else:
        print(f"\n✓ API Key found (length: {len(api_key)})")

    # Run all tests
    tests = [
        ("get_fundamentals", test_get_fundamentals),
        ("get_balance_sheet", test_get_balance_sheet),
        ("get_cashflow", test_get_cashflow),
        ("get_income_statement", test_get_income_statement),
        ("get_earnings_history", test_get_earnings_history),
        ("get_earnings_calendar", test_get_earnings_calendar),
        ("get_earnings_estimates", test_get_earnings_estimates),
        ("get_dividends", test_get_dividends),
        ("get_splits", test_get_splits),
    ]

    results = {}
    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"\n✗ Unexpected error in {test_name}: {e}")
            results[test_name] = False

    # Summary
    print_section("TEST SUMMARY")
    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for test_name, passed_test in results.items():
        status = "✓ PASSED" if passed_test else "✗ FAILED"
        print(f"{status}: {test_name}")

    print(f"\n{'=' * 80}")
    print(f"Total: {passed}/{total} tests passed")
    print(f"{'=' * 80}\n")

    if passed == total:
        print("🎉 All tests passed!")
    else:
        print(f"⚠️  {total - passed} test(s) failed")


if __name__ == "__main__":
    main()
