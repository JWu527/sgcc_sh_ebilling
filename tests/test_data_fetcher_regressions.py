"""Behavioral regression tests for the Shanghai gas account fixes.

The upstream module imports browser and OCR packages at import time.  These
tests parse and execute only the two pure helper functions that are used by
the real bill-query path, so they need no network, credentials, or browser.
"""

from __future__ import annotations

import ast
from pathlib import Path
import types
import unittest


SOURCE = Path(__file__).parents[1] / "scripts" / "data_fetcher.py"


def _load_helpers():
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"), filename=str(SOURCE))
    names = {"_build_shrq_bill_query", "_write_shrq_bill_slot"}
    nodes = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    namespace = {"time": types.SimpleNamespace(time=lambda: 1_700_000_000)}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(SOURCE), "exec"), namespace)
    return namespace["_build_shrq_bill_query"], namespace["_write_shrq_bill_slot"]


class DataFetcherRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.text = SOURCE.read_text(encoding="utf-8")
        build_query, write_slot = _load_helpers()
        cls.build_query = staticmethod(build_query)
        cls.write_slot = staticmethod(write_slot)

    def test_bill_query_uses_account_company_code(self) -> None:
        query = self.build_query({"accountId": "acct-1", "companyCode": "SH"}, timestamp=123)
        self.assertEqual(query["customerId"], "acct-1")
        self.assertEqual(query["companyCode"], "SH")
        self.assertEqual(query["timestamp"], 123)

    def test_bill_query_keeps_pd_only_as_missing_code_fallback(self) -> None:
        query = self.build_query({"accountId": "acct-legacy"}, timestamp=123)
        self.assertEqual(query["companyCode"], "PD")

    def test_failed_first_account_does_not_shift_successful_second_account(self) -> None:
        yearly = [None, None]
        usage = [None, None]
        charge = [None, None]
        month = [None, None]

        # First account represents a non-0000 response: the real path leaves
        # its preallocated slot untouched.
        first_response = {"resultCode": "1001", "bills": []}
        if first_response["resultCode"] == "0000":
            self.write_slot(yearly, usage, charge, month, 0, first_response["bills"])

        second_response = {
            "resultCode": "0000",
            "bills": [
                {
                    "yearConsumption": "987",
                    "consumption": "42",
                    "money": "126.50",
                    "billYM": "2024-04",
                }
            ],
        }
        if second_response["resultCode"] == "0000":
            self.assertTrue(
                self.write_slot(yearly, usage, charge, month, 1, second_response["bills"])
            )

        self.assertEqual(yearly, [None, "987"])
        self.assertEqual(usage, [None, "42"])
        self.assertEqual(charge, [None, "126.50"])
        self.assertEqual(month, [None, "2024-04"])

    def test_real_query_path_calls_both_helpers(self) -> None:
        self.assertIn("query_data = _build_shrq_bill_query(user)", self.text)
        self.assertIn("_write_shrq_bill_slot(", self.text)

    def test_source_compiles(self) -> None:
        compile(self.text, str(SOURCE), "exec")


if __name__ == "__main__":
    unittest.main()
