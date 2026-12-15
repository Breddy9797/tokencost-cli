"""Unit tests for tokencost-cli."""

import tempfile
import unittest
from pathlib import Path

from tokencost_cli.cli import main
from tokencost_cli.estimator import calculate_cost_usd, estimate_directory, estimate_tokens


class TestTokenCostEstimator(unittest.TestCase):
    def test_estimate_tokens_basic(self) -> None:
        self.assertEqual(estimate_tokens(""), 0)
        tokens = estimate_tokens("Summarize the pull request diff and highlight security risks.")
        self.assertGreaterEqual(tokens, 8)
        self.assertLessEqual(tokens, 20)

    def test_calculate_cost_usd(self) -> None:
        cost = calculate_cost_usd(1_000_000, 500_000, "gpt-6.3-astra")
        self.assertAlmostEqual(cost, 12.5, places=4)
        with self.assertRaises(ValueError):
            calculate_cost_usd(100, 100, "nonexistent-model")

    def test_directory_budget_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "prompt.md").write_text("Explain this Python module.\n" * 50, encoding="utf-8")
            report = estimate_directory(root, model="gpt-6-luna", max_context_ratio=0.0001)
            self.assertTrue(report["exceeds_budget"])
            self.assertEqual(report["file_count"], 1)

            self.assertEqual(main(["models"]), 0)
            self.assertEqual(main(["analyze", str(root), "--format", "markdown"]), 0)
            self.assertEqual(
                main(["analyze", str(root), "--max-context-ratio", "0.0001"]), 1
            )


if __name__ == "__main__":
    unittest.main()
