"""Offline tests: no API keys, network or CV needed."""
import io
import unittest
from unittest import mock

from openpyxl import load_workbook

from app import letter, llm, scoring, sheet
from app.keywords import find_skills, required_years

CV = "Python SQL PyTorch Docker machine learning"
STRONG_JD = "Need Python, SQL, PyTorch and Docker. 2+ years experience."


class Keywords(unittest.TestCase):
    def test_finds_skills_as_whole_words(self):
        self.assertEqual(find_skills("PySpark, NLP and CI/CD"), ["NLP", "Spark", "CI/CD"])
        self.assertEqual(find_skills("JavaScript and digital storage"), [])

    def test_required_years(self):
        self.assertEqual(required_years("5-8 years"), 5)
        self.assertEqual(required_years("Minimum of five years in data science"), 5)
        self.assertIsNone(required_years("a 175-year history of innovation"))


class Scoring(unittest.TestCase):
    def test_seniority_penalty(self):
        facts = scoring.keyword_check(CV, "Engineer", "Python, SQL, Docker. 6+ years experience.")
        self.assertEqual(facts["experience_penalty"], scoring.SENIOR_PENALTY)

    @mock.patch.object(scoring, "check_ready", return_value=CV)
    def test_weak_match_uses_no_ai(self, _):
        with mock.patch.object(scoring, "call_llm") as ai:
            result = scoring.score_job("Engineer", "X", "Java, Kafka, Spark and Scala.")
        ai.assert_not_called()
        self.assertIsNone(result.ai_score)

    @mock.patch.object(scoring, "check_ready", return_value=CV)
    def test_limit_falls_back_to_keywords(self, _):
        with mock.patch.object(scoring, "call_llm", side_effect=llm.LimitReached):
            result = scoring.score_job("Engineer", "X", STRONG_JD)
        self.assertEqual(result.match_score, 10)
        self.assertIn("Groq limit", result.summary)


class LetterRules(unittest.TestCase):
    def test_rejects_banned_words_and_invented_numbers(self):
        issues = " ".join(letter.problems(["I am passionate.", "I cut costs by 99 percent."], "no figures"))
        self.assertIn("passionate", issues)
        self.assertIn("99", issues)

    def test_accepts_clean_letter(self):
        self.assertEqual(letter.problems(["I am applying.", "I built a well-tested tool."], ""), [])


class Spreadsheet(unittest.TestCase):
    def test_links_are_clickable_and_text_is_not_a_formula(self):
        data = sheet.make_xlsx([{"match_score": 7.5, "job_url": "https://example.com/1", "job_title": "=1+1"}])
        cells = load_workbook(io.BytesIO(data)).active[2]
        self.assertEqual(cells[0].value, 7.5)
        self.assertEqual(cells[1].hyperlink.target, "https://example.com/1")
        self.assertEqual(cells[2].data_type, "s")


if __name__ == "__main__":
    unittest.main()
