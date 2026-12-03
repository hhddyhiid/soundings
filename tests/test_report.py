"""Rendering: citations resolve, numbers are evidenced, SVG escapes."""

import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from helpers import TEST_WALLET, demo_result

from soundings.models import MarketReport, TokenReport
from soundings.report import money, pct, render_card_svg, render_json, render_markdown, write_outputs


class MarkdownTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = demo_result()
        cls.text = render_markdown(cls.result)

    def test_headline_present(self):
        self.assertIn(self.result.report.headline, self.text)

    def test_all_sections_present(self):
        for heading in ("## The desk", "## What the numbers say", "## What each token actually absorbs",
                        "## Fresh launches (Coingecko)", "## How it is measured", "## Provenance",
                        "## Limitations", "## Attribution"):
            self.assertIn(heading, self.text)

    def test_every_citation_resolves(self):
        refs = set(re.findall(r"\[E(\d+)\]", self.text))
        self.assertTrue(refs)
        for number in refs:
            index = int(number) - 1
            self.assertLess(index, len(self.result.ledger), f"[E{number}] out of range")

    def test_attribution_names_coingecko(self):
        self.assertIn("CoinGecko", self.text)
        self.assertIn("coingecko.com", self.text)

    def test_findings_mention_the_lookalike_pool(self):
        self.assertIn("STONK", self.text)
        self.assertIn("look-alike", self.text)

    def test_tables_have_rows_for_every_token(self):
        for token in self.result.report.tokens:
            self.assertIn(f"**{token.token.symbol}**", self.text)

    def test_no_placeholder_lorem(self):
        self.assertNotIn("Lorem", self.text)
        self.assertNotIn("TODO", self.text)


class NumberFormatTests(unittest.TestCase):
    def test_money_scales(self):
        self.assertEqual(money(1_234), "$1,234")
        self.assertEqual(money(2_500_000), "$2.50M")
        self.assertEqual(money(None), "n/a")

    def test_pct(self):
        self.assertEqual(pct(0.0223), "2.2%")
        self.assertEqual(pct(None), "n/a")


class JsonTests(unittest.TestCase):
    def test_json_round_trips(self):
        result = demo_result()
        payload = json.loads(render_json(result))
        self.assertEqual(len(payload["tokens"]), 5)
        self.assertEqual(len(payload["evidence"]), len(result.ledger))
        self.assertIn("headline", payload)

    def test_json_depth_is_bounded_flag(self):
        payload = json.loads(render_json(demo_result()))
        for token in payload["tokens"]:
            self.assertTrue(token["depth"]["bounded"])

    def test_json_marks_synthetic_wallet_note(self):
        payload = json.loads(render_json(demo_result(symbols=["Solve"], wallet=TEST_WALLET)))
        wallet = payload["tokens"][0]["wallets"][0]
        self.assertIn("SYNTHETIC", wallet["source_note"])


class SvgTests(unittest.TestCase):
    def test_svg_is_valid_xml(self):
        result = demo_result()
        svg = render_card_svg(result.report, result.ledger)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))

    def test_svg_escapes_markup_in_names(self):
        result = demo_result()
        evil = "<script>alert(1)</script>"
        result.report.tokens[0].token = type(result.report.tokens[0].token)(
            symbol=evil, mint="x", decimals=6, quote_mint="y", venue="v")
        svg = render_card_svg(result.report, result.ledger)
        ET.fromstring(svg)  # still parseable
        self.assertNotIn("<script>", svg)

    def test_svg_mentions_sources(self):
        result = demo_result()
        self.assertIn("Coingecko", render_card_svg(result.report, result.ledger))


class OutputTests(unittest.TestCase):
    def test_write_outputs(self):
        result = demo_result()
        with tempfile.TemporaryDirectory() as tmp:
            paths = write_outputs(result, Path(tmp))
            for path in paths.values():
                self.assertTrue(path.exists(), path)
            self.assertEqual(set(paths), {"markdown", "json", "card"})
            self.assertGreater(paths["markdown"].stat().st_size, 2_000)


if __name__ == "__main__":
    unittest.main()
