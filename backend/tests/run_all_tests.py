"""
Master Offline Test Runner for VORA Backend
===========================================
Runs all offline unit test suites without any external network calls:
- test_country_resolution
- test_evidence_preservation
- test_financial_validation
- test_claim_verification
- test_report_compatibility
"""
import os
import sys
import unittest

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

# Ensure Redis is disabled for pure offline testing
from config import settings
settings.redis_url = ""


def run_suite():
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    # Discover and add test modules
    test_dir = os.path.dirname(__file__)
    discovered = loader.discover(start_dir=test_dir, pattern="test_*.py")
    suite.addTests(discovered)

    print("=" * 70)
    print("VORA BACKEND DATA ACCURACY & VERIFICATION OFFLINE TEST SUITE")
    print("All tests run in offline mode (mocked HTTP / zero live API calls)")
    print("=" * 70)

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("=" * 70)
    print(f"Tests run: {result.testsRun}")
    print(f"Errors: {len(result.errors)}")
    print(f"Failures: {len(result.failures)}")
    print(f"Skipped: {len(result.skipped)}")
    print("=" * 70)

    if result.wasSuccessful():
        print("ALL OFFLINE TESTS PASSED SUCCESSFULLY! [OK]")
        return 0
    else:
        print("SOME TESTS FAILED.")
        return 1


if __name__ == "__main__":
    sys.exit(run_suite())
