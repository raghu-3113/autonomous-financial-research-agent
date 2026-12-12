import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP))

from classifier.intent_classifier import classify_query, resolve_ticker
from tools.financial_api import get_company_news
from tools.tool_registry import TOOLS
from validation.challenge_suite import CHALLENGES
from workflow.graph_builder import build_graph


class ResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = build_graph()

    def test_original_queries(self):
        for case in CHALLENGES:
            with self.subTest(case=case["id"]):
                self.assertEqual(classify_query(case["query"]), case["type"])

    def test_invalid_input(self):
        for question in [
            "",
            "Unknown Corp",
            "apple and nvidia",
            "AAPL" + " " * 2 + "x" * 501,
            "pineapple",
        ]:
            with self.assertRaises(ValueError):
                resolve_ticker(question)

    def test_filing_year(self):
        for query in ["TSLA FY2026 earnings", "Apple 2023 risks", "NVDA 2024 vs 2025"]:
            with self.assertRaises(ValueError):
                self.graph.invoke({"query": query})

    def test_annual_filings(self):
        for ticker, last in [("AAPL", 2026), ("NVDA", 2026), ("TSLA", 2025)]:
            for year in range(2024, last + 1):
                for query in [
                    f"{ticker} FY{year} risks",
                    f"{ticker} {year} revenue",
                    f"{ticker} business model {year}",
                ]:
                    docs = self.graph.invoke({"query": query})["retrieved_docs"]
                    self.assertTrue(docs, query)
                    for doc in docs:
                        self.assertTrue(doc["date"].startswith(str(year)))
                        self.assertIn(doc["date"], doc["url"])
            result = self.graph.invoke({"query": f"latest {ticker} SEC filing"})
            self.assertIn(f"FY{last}", result["report"])
            self.assertTrue(result["retrieved_docs"][0]["date"].startswith(str(last)))

    def test_reports_match_issuers(self):
        for question, ticker, expected in [
            ("What supply chain risks does Apple face?", "AAPL", "supply chain"),
            (
                "What export control risks does NVIDIA disclose?",
                "NVDA",
                "export control",
            ),
            ("How did Tesla's revenue change in 2024?", "TSLA", "$97.69 billion"),
            ("How did Tesla's revenue change in 2025?", "TSLA", "$94.83 billion"),
        ]:
            with self.subTest(ticker=ticker):
                result = self.graph.invoke({"query": question})
                self.assertEqual(result["ticker"], ticker)
                self.assertIn(expected, result["final_response"].splitlines()[0])
                self.assertEqual(
                    result["evaluation"]["verification_status"], "Extracts matched"
                )
                for row in result["retrieved_docs"]:
                    self.assertIn("/" + ticker.lower() + "-", row["url"])
                    self.assertIn(row["url"], result["report"])

    def test_live_is_opt_in(self):
        with patch.dict(TOOLS, stock_price=unittest.mock.Mock()) as registry:
            result = self.graph.invoke({"query": "TSLA stock price"})
            registry["stock_price"].assert_not_called()
            self.assertEqual(result["evaluation"]["verification_status"], "No evidence")

    def test_empty_and_failed_tools(self):
        for provider in [
            lambda _: [],
            unittest.mock.Mock(side_effect=RuntimeError("private")),
        ]:
            with patch.dict(TOOLS, stock_price=provider):
                result = self.graph.invoke({"query": "NVDA price", "live": True})
                self.assertNotIn("private", result["report"])
                self.assertEqual(result["evaluation"]["observation_coverage"], 0)

    def test_partial_outage(self):
        with patch.dict(
            TOOLS, company_news=unittest.mock.Mock(side_effect=TimeoutError)
        ):
            result = self.graph.invoke({"query": "Apple risk", "live": True})
            self.assertEqual(result["evaluation"]["tool_success_rate"], 50)
            self.assertTrue(result["retrieved_docs"])

    def test_news_formats(self):
        with patch("tools.financial_api._stock") as stock:
            stock.return_value.get_news.return_value = [
                {"title": "Unrelated sector news"},
                {"title": "Apple launches"},
                {
                    "content": {
                        "title": "AAPL update",
                        "canonicalUrl": {"url": "javascript:bad"},
                    }
                },
                {},
            ]
            rows = get_company_news("AAPL")
            self.assertEqual(
                [r["text"] for r in rows], ["Apple launches", "AAPL update"]
            )
            self.assertTrue(rows[1]["url"].startswith("https://"))

    def test_unknown_review_fails_closed(self):
        for text in ["Claim [999]", "No citation", "A claim [1]"]:
            with (
                patch("workflow.synthesis_node.ask_llm", return_value=text),
                patch("workflow.verification_node.ask_llm", return_value="Unclear"),
            ):
                result = self.graph.invoke({"query": "Apple risks", "use_model": True})
                self.assertEqual(
                    result["evaluation"]["verification_status"], "Review needed"
                )

    def test_model_outage(self):
        with patch("workflow.synthesis_node.ask_llm", side_effect=TimeoutError):
            result = self.graph.invoke({"query": "NVIDIA risks", "use_model": True})
            self.assertFalse(result["generated"])
            self.assertIn("timed out", result["model_warning"])
            self.assertIn("Source excerpts", result["report"])

    @patch.dict(os.environ, OPENROUTER_API_KEY="other-provider")
    def test_wrong_provider_key_stays_local(self):
        with patch.object(httpx.Client, "send") as send:
            result = self.graph.invoke({"query": "Apple risks", "use_model": True})
            send.assert_not_called()
            self.assertIn("openrouter.ai/settings/keys", result["model_warning"])
            self.assertNotIn("other-provider", str(result))

    @patch.dict(os.environ, OPENROUTER_API_KEY="sk-or-test-only", OPENROUTER_MODEL="")
    def test_free_router(self):
        def reply(request):
            self.assertEqual(json.loads(request.content)["model"], "openrouter/free")
            text = next(answers)
            return httpx.Response(
                200, json={"choices": [{"message": {"content": text}}]}
            )

        answers = iter(["A finding [1]", "SUPPORTED", ""])
        with patch.object(httpx.HTTPTransport, "handle_request", side_effect=reply):
            question = {"query": "Apple risks", "use_model": True}
            result = self.graph.invoke(question)
            self.assertTrue(result["generated"])
            self.assertEqual(
                result["evaluation"]["verification_status"], "Model reviewed"
            )
            empty = self.graph.invoke(question)
            self.assertIn("no answer", empty["model_warning"])
            self.assertIn("Source excerpts", empty["report"])

    @patch.dict(
        os.environ,
        OPENROUTER_API_KEY="sk-or-test-only",
        OPENROUTER_MODEL="openrouter/free",
    )
    def test_dashboard_provider_errors(self):
        app = AppTest.from_file(str(APP / "dashboard.py"), default_timeout=20).run()
        app.toggle[1].set_value(True)
        for code in (400, 401, 402, 403, 404, 429, 502, 503):
            with (
                self.subTest(code=code),
                patch.object(
                    httpx.HTTPTransport,
                    "handle_request",
                    return_value=httpx.Response(
                        code, json={"error": {"message": "private"}}
                    ),
                ),
            ):
                next(b for b in app.button if b.label == "Run research").click().run()
                self.assertFalse(app.exception)
                self.assertIn(str(code), app.warning[0].value)
                self.assertNotIn("private", str(app.session_state["result"]))
                self.assertIn("Source excerpts", app.session_state["result"]["report"])
                self.assertTrue(any("Free router" in c.value for c in app.caption))

    def test_dashboard_sessions(self):
        def open_app():
            return AppTest.from_file(
                str(APP / "dashboard.py"), default_timeout=20
            ).run()

        app = open_app()
        self.assertFalse(app.exception)
        app.text_input[0].set_value("Tesla revenue")
        next(b for b in app.button if b.label == "Run research").click().run()
        self.assertEqual(app.session_state["history"][0]["ticker"], "TSLA")
        self.assertFalse(open_app().session_state["history"])
        next(b for b in app.button if b.label == "Clear session").click().run()
        self.assertFalse(app.session_state["history"])
        self.assertFalse(app.exception)
