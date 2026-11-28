import math
import re
import unittest
from pathlib import Path

from paperassist import (
    ExtractiveBackend,
    comparison_matrix,
    load_corpus,
    reading_list,
    research_brief,
    search,
)


CORPUS_PATH = Path(__file__).resolve().parent / "papers.json"


class PaperAssistTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load_corpus(CORPUS_PATH)

    def test_load_corpus_has_eight_papers(self):
        self.assertEqual(len(self.corpus), 8)

    def test_graph_intrusion_detection_search(self):
        results = search(self.corpus, "graph intrusion detection")
        self.assertGreaterEqual(len(results), 3)
        self.assertIn("Graph", results[0][0].title)

    def test_matrix_contains_header_and_all_titles(self):
        matrix = comparison_matrix(self.corpus)
        self.assertIn(
            "| 论文 | 年份 | 方法 | 数据集 | 关键结果 | 局限 |",
            matrix,
        )
        for paper in self.corpus:
            self.assertIn(paper.title, matrix)

    def test_open_world_brief_has_required_sections(self):
        brief = research_brief(
            self.corpus, "open world intrusion detection"
        )
        self.assertIn("研究简报", brief)
        self.assertIn("方法分布", brief)
        self.assertIn("待解决问题", brief)
        self.assertRegex(brief, r"相关文献（[1-9]\d* 篇）")

    def test_reading_list_has_eight_descending_scores(self):
        output = reading_list(self.corpus)
        lines = output.strip().splitlines()
        self.assertEqual(len(lines), 8)

        scores = []
        for line in lines:
            match = re.match(r"^\d+\. \[(-?\d+\.\d{3})\]", line)
            self.assertIsNotNone(match)
            scores.append(float(match.group(1)))

        self.assertEqual(scores, sorted(scores, reverse=True))

        expected_scores = sorted(
            (
                round(math.log1p(paper.citations) + (paper.year - 2020) * 0.5, 3)
                for paper in self.corpus
            ),
            reverse=True,
        )
        self.assertEqual(scores, expected_scores)

    def test_extractive_backend_returns_first_sentence(self):
        backend = ExtractiveBackend()
        self.assertEqual(
            backend.summarize("First sentence. Second sentence."),
            "First sentence",
        )
        self.assertEqual(
            backend.summarize("第一句。第二句。"),
            "第一句",
        )


if __name__ == "__main__":
    unittest.main()
