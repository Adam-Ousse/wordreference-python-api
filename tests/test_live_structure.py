import os
import unittest

from wordreference import WordReferenceClient


LIVE_TESTS_ENABLED = os.environ.get("WORDREFERENCE_LIVE_TESTS") == "1"


@unittest.skipUnless(LIVE_TESTS_ENABLED, "set WORDREFERENCE_LIVE_TESTS=1 to check live WordReference structure")
class LiveWordReferenceStructureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = WordReferenceClient()

    def test_translation_structure(self):
        result = self.client.translate("rainbow", "en", "es")

        self.assertEqual(result.word.lower(), "rainbow")
        self.assertTrue(result.audio, "expected audio URLs from window.audioFiles")
        self.assertTrue(result.pronunciations, "expected pronunciation data")
        self.assertTrue(result.sections, "expected translation sections")
        self.assertTrue(result.sections[0].entries, "expected translation entries")
        self.assertTrue(result.sections[0].entries[0].targets, "expected translation targets")

    def test_english_reference_structures(self):
        definition = self.client.definition("rainbow")
        synonyms = self.client.synonyms("rainbow")
        usage = self.client.usage("affect")
        collocations = self.client.collocations("rainbow")
        conjugation = self.client.conjugation("run")

        self.assertTrue(definition.entries, "expected definition entries")
        self.assertTrue(definition.entries[0].definitions, "expected definition text")
        self.assertIn("iris", synonyms.synonyms, "expected known synonym from thesaurus page")
        self.assertTrue(usage.topics, "expected English usage topics")
        self.assertTrue(collocations.sections, "expected collocation sections")
        self.assertIn("simple past", conjugation.forms, "expected normalized conjugation tense")
        self.assertEqual(conjugation.forms["simple past"].get("I"), "ran")


if __name__ == "__main__":
    unittest.main()
