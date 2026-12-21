"""Sınaq köməkçisi: hook-un critic qəbzini təqlid edir. İstifadə: make_critique_receipt.py reports/<ad>.critique.json"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
import verify_report  # noqa: E402
if os.path.exists(sys.argv[1]):
    verify_report.critique_receipt(sys.argv[1])
