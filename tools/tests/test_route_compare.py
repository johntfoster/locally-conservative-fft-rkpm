"""Verify routing authority, uncertainty handling, and offline operation."""
import importlib.util
from pathlib import Path
import unittest
import urllib.error

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("route_compare", ROOT / "tools/route_compare.py")
routing = importlib.util.module_from_spec(spec)
spec.loader.exec_module(routing)


def response(payload, timeout):
    return {"model": "test", "results": [
        {"label": "not applicable", "confidence": 0.95} for _ in payload["inputs"]
    ]}


class RoutingTests(unittest.TestCase):
    def test_offline_never_calls_transport(self):
        def forbidden(*args):
            self.fail("offline mode made a network call")
        result = routing.compare("Review citations", offline=True, transport=forbidden)
        self.assertEqual(result["classifier"]["status"], "offline")
        self.assertIn("latex-citation-verifier", result["baseline"]["skills"])

    def test_compound_requirements_survive_negative_classifier(self):
        result = routing.compare("Review citation and commit", transport=response)
        required = result["explicit_requirements"]["skills"]
        self.assertIn("commit", required)
        self.assertIn("latex-citation-verifier", required)
        self.assertEqual(result["baseline"]["skills"], ["commit"])
        self.assertTrue(result["classifier"]["no_applicable_skill"])

    def test_named_skill_preserved(self):
        result = routing.compare("Use foster-technical-prose", transport=response)
        self.assertIn("foster-technical-prose", result["explicit_requirements"]["skills"])

    def test_multiple_suggestions_and_uncertainty(self):
        def transport(payload, timeout):
            result = response(payload, timeout)
            result["results"][:4] = [
                {"label": "applicable", "confidence": 0.9},
                {"label": "applicable", "confidence": 0.85},
                {"label": "not applicable", "confidence": None},
                {"label": "applicable", "confidence": 0.6},
            ]
            return result
        classifier = routing.compare("Synthetic task", transport=transport)["classifier"]
        self.assertEqual(len(classifier["suggestions"]), 2)
        self.assertEqual(len(classifier["review"]), 2)

    def test_failure_preserves_baseline(self):
        expected = routing.compare("Check equation", offline=True)["baseline"]
        failures = [TimeoutError(), urllib.error.HTTPError("https://classifier.dev", 429, "", {}, None)]
        for failure in failures:
            with self.subTest(failure=type(failure)):
                def transport(*args):
                    raise failure
                result = routing.compare("Check equation", transport=transport)
                self.assertEqual(result["baseline"], expected)
                self.assertEqual(result["classifier"]["status"], "fallback")

    def test_invalid_responses_fall_back_without_partial_suggestions(self):
        for bad in (None, {}, {"results": []}, {"label": "invented", "confidence": 1},
                    {"label": "applicable", "confidence": float("nan")},
                    {"label": "applicable", "confidence": True}):
            with self.subTest(bad=bad):
                def transport(payload, timeout):
                    if isinstance(bad, dict) and "label" in bad:
                        result = response(payload, timeout)
                        result["results"][-1] = bad
                        return result
                    return bad
                result = routing.compare("Synthetic task", transport=transport)
                self.assertEqual(result["classifier"]["status"], "fallback")
                self.assertEqual(result["classifier"]["suggestions"], [])

    def test_only_task_and_catalog_sent(self):
        def transport(payload, timeout):
            self.assertEqual(set(payload), {"labels", "inputs", "tier", "instructions"})
            self.assertIn("Synthetic task", payload["instructions"])
            return response(payload, timeout)
        result = routing.compare("Synthetic task", transport=transport)
        self.assertNotIn("Synthetic task", str(result))

    def test_bad_options_rejected_before_network(self):
        for options in ({"threshold": float("nan")}, {"timeout": -1}, {"threshold": 0.1}):
            with self.assertRaises(ValueError):
                routing.compare("Task", **options)

    def test_evaluation_excludes_unavailable_classifier(self):
        cases = [{"id": "unrelated", "query": "Plan a birthday dinner", "expected": []}]
        result = routing.evaluate(cases, offline=True)
        self.assertEqual(result["summary"]["classifier"]["evaluated"], 0)
        self.assertEqual(result["summary"]["baseline"]["evaluated"], 1)

    def test_metrics_penalize_extra_and_missing_skills(self):
        self.assertEqual(routing.metrics(["a", "b"], ["b", "c"]),
                         {"tp": 1, "fp": 1, "fn": 1, "exact": False})


if __name__ == "__main__":
    unittest.main()
