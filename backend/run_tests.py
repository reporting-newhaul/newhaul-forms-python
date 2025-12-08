#!/usr/bin/env python
# =============================================================================
# Form Builder - Test Runner Script
# Created: 2025-12-07
# Description: Convenient script to run tests with various options
# =============================================================================
"""
Test runner script for Form Builder.

Usage:
    python run_tests.py                    # Run all tests
    python run_tests.py --fast             # Run fast tests only (exclude slow)
    python run_tests.py --app users        # Run tests for specific app
    python run_tests.py --coverage         # Run with coverage report
    python run_tests.py --verbose          # Verbose output
    python run_tests.py --failed           # Re-run only failed tests
    python run_tests.py -k "test_create"   # Run tests matching pattern
"""

import argparse
import subprocess
import sys
import os


def main():
    parser = argparse.ArgumentParser(description='Run Form Builder tests')
    
    parser.add_argument('--fast', action='store_true',
                       help='Exclude slow tests')
    parser.add_argument('--app', type=str,
                       help='Run tests for specific app (e.g., users, forms)')
    parser.add_argument('--coverage', action='store_true',
                       help='Generate coverage report')
    parser.add_argument('--html', action='store_true',
                       help='Generate HTML coverage report')
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='Verbose output')
    parser.add_argument('--failed', action='store_true',
                       help='Re-run only failed tests')
    parser.add_argument('-k', type=str,
                       help='Run tests matching pattern')
    parser.add_argument('--parallel', '-n', type=str, default=None,
                       help='Run tests in parallel (e.g., -n auto)')
    parser.add_argument('--debug', action='store_true',
                       help='Enable debug mode (drop into debugger on failure)')
    parser.add_argument('--unit', action='store_true',
                       help='Run only unit tests')
    parser.add_argument('--integration', action='store_true',
                       help='Run only integration tests')
    parser.add_argument('--no-cov', action='store_true',
                       help='Disable coverage')
    
    args = parser.parse_args()
    
    # Build pytest command
    cmd = ['pytest']
    
    # Test path
    if args.app:
        cmd.append(f'apps/{args.app}/tests.py')
    
    # Markers
    markers = []
    if args.fast:
        markers.append('not slow')
    if args.unit:
        markers.append('unit')
    if args.integration:
        markers.append('integration')
    
    if markers:
        cmd.extend(['-m', ' and '.join(markers)])
    
    # Pattern matching
    if args.k:
        cmd.extend(['-k', args.k])
    
    # Verbose
    if args.verbose:
        cmd.append('-vv')
    
    # Failed only
    if args.failed:
        cmd.append('--lf')
    
    # Parallel execution
    if args.parallel:
        cmd.extend(['-n', args.parallel])
    
    # Coverage
    if args.no_cov:
        cmd.append('--no-cov')
    elif args.coverage or args.html:
        cmd.append('--cov=apps')
        cmd.append('--cov-report=term-missing')
        if args.html:
            cmd.append('--cov-report=html:htmlcov')
    
    # Debug mode
    if args.debug:
        cmd.extend(['--pdb', '-x'])
    
    # Print command
    print(f"Running: {' '.join(cmd)}")
    print("-" * 60)
    
    # Set Django settings
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'formbuilder.settings.test')
    
    # Run tests
    result = subprocess.run(cmd, cwd=os.path.dirname(__file__))
    
    return result.returncode


if __name__ == '__main__':
    sys.exit(main())
