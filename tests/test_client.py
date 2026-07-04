import unittest

from wordreference import WordReferenceClient
from wordreference.client import (
    parse_collocations_page,
    parse_conjugation_page,
    parse_definition_page,
    parse_synonyms_page,
    parse_translation_page,
    parse_usage_page,
)


HTML = """
<html>
  <body>
    <div id="articleHead">
      <h1 class="headerWord">rainbow</h1>
      <div id='listen_widget'>
        <script>window.audioFiles = ['/audio/en/uk/general/en069238.mp3','/audio/en/us/us/en069238.mp3',];</script>
      </div>
      <div id='pronunciation_widget'>
        <div class='pwrapper'>
          <span class='tooltip pronWidget'>UK:<span>tooltip</span></span>
          <span class='pronWR tooltip pronWidget' dir='ltr'><span>tooltip</span>/ˈreɪnbəʊ/</span>
          <span class='tooltip pronWidget'>US:<span>tooltip</span></span>
          <span class='pronRH tooltip pronWidget' dir='ltr'><span>tooltip</span>/ˈreɪnˌboʊ/</span>
        </div>
      </div>
    </div>
    <table class="WRD" data-dict="enes">
      <tr class="wrtopsection"><td colspan="3" title="Principal Translations"><strong>Principal Translations</strong></td></tr>
      <tr class="langHeader"><td class="FrWrd">English</td><td></td><td class="ToWrd">Spanish</td></tr>
      <tr class="odd" id="enes:24889:1">
        <td class="FrWrd"><strong>rainbow</strong> <em class="POS2">n</em></td>
        <td>(arc of colour)</td>
        <td class="ToWrd">arcoíris <em class="POS2">nm inv</em></td>
      </tr>
      <tr class="odd"><td></td><td></td><td class="ToWrd">arco iris <em class="POS2">loc nom m</em></td></tr>
      <tr class="odd"><td></td><td colspan="2" class="FrEx"><span>After the rain, Daisy saw a rainbow.</span></td></tr>
      <tr class="odd"><td></td><td colspan="2" class="ToEx">Después de la lluvia, Daisy vio un arcoíris.</td></tr>
    </table>
  </body>
</html>
"""


class ParseTranslationPageTests(unittest.TestCase):
    def test_parse_current_wordreference_shape(self):
        result = parse_translation_page(
            HTML,
            from_language="en",
            to_language="es",
            url="https://www.wordreference.com/enes/rainbow",
        )

        self.assertEqual(result.word, "rainbow")
        self.assertEqual(result.audio[0], "https://www.wordreference.com/audio/en/uk/general/en069238.mp3")
        self.assertEqual(result.pronunciations[0].label, "UK")
        self.assertEqual(result.pronunciations[0].value, "/ˈreɪnbəʊ/")
        self.assertEqual(result.sections[0].title, "Principal Translations")

        entry = result.sections[0].entries[0]
        self.assertEqual(entry.source, "rainbow")
        self.assertEqual(entry.source_part_of_speech, "n")
        self.assertEqual(entry.sense, "arc of colour")
        self.assertEqual(entry.targets[0].text, "arcoíris")
        self.assertEqual(entry.targets[0].part_of_speech, "nm inv")
        self.assertEqual(entry.targets[1].text, "arco iris")
        self.assertEqual(entry.examples[0].source, "After the rain, Daisy saw a rainbow.")
        self.assertEqual(entry.examples[0].target, "Después de la lluvia, Daisy vio un arcoíris.")


class ClientTests(unittest.TestCase):
    def test_url_escapes_word(self):
        client = WordReferenceClient()

        self.assertEqual(
            client._url("ice cream", "en", "fr"),
            "https://www.wordreference.com/enfr/ice%20cream",
        )

    def test_extra_url_builders(self):
        client = WordReferenceClient()

        self.assertEqual(client.definition_url("ice cream"), "https://www.wordreference.com/definition/ice%20cream")
        self.assertEqual(client.synonyms_url("ice cream"), "https://www.wordreference.com/synonyms/ice%20cream")
        self.assertEqual(client.usage_url("which"), "https://www.wordreference.com/EnglishUsage/which")
        self.assertEqual(
            client.collocations_url("ice cream"),
            "https://www.wordreference.com/EnglishCollocations/ice%20cream",
        )
        self.assertEqual(client.conjugation_url("run away"), "https://www.wordreference.com/conj/enverbs.aspx?v=run%20away")


class ExtraPageParserTests(unittest.TestCase):
    def test_parse_definition_page(self):
        result = parse_definition_page(
            """
            <div id="article"><div class="entryRH trans clickable">
              <span class="rh_me">rainbow</span><em class="tooltip rh_pron">/x/<span>tooltip</span></em>
              <span class="rh_pdef"><span class="rh_pos">n.</span></span>
              <ol><li><span class="rh_def">a bow of colors:<span class="rh_ex">a rainbow appeared.</span></span></li></ol>
            </div></div>
            """,
            word="rainbow",
            url="https://example.test/definition/rainbow",
        )

        self.assertEqual(result.entries[0].headword, "rainbow")
        self.assertEqual(result.entries[0].pronunciations, ["/x/"])
        self.assertEqual(result.entries[0].definitions[0].part_of_speech, "n.")
        self.assertEqual(result.entries[0].definitions[0].text, "a bow of colors")
        self.assertEqual(result.entries[0].definitions[0].examples, ["a rainbow appeared."])

    def test_parse_synonyms_page(self):
        result = parse_synonyms_page(
            """
            <div id="article">
              <div class="clickable engthes"><span>iris</span>, <span>spectrum</span>
                <a href="/EnglishCollocations/spectrum"><span>Collocations</span></a>
              </div>
              <div class="FTlist"><a>colorful</a></div>
            </div>
            """,
            word="rainbow",
            url="https://example.test/synonyms/rainbow",
        )

        self.assertEqual(result.synonyms, ["iris", "spectrum"])
        self.assertEqual(result.related_terms, ["colorful"])

    def test_parse_usage_page(self):
        result = parse_usage_page(
            """
            <div id="article"><div class="entryEU trans clickable">
              <div class="hwData">affect - effect</div>
              <div class="SBHD">affect</div>
              <div class="DEFN">Affect is a verb.</div>
              <div class="EGPH">Noise can affect sleep.</div>
            </div></div>
            """,
            word="affect",
            url="https://example.test/EnglishUsage/affect",
        )

        self.assertEqual(result.title, "affect - effect")
        self.assertEqual(result.topics[0].heading, "affect")
        self.assertEqual(result.topics[0].notes, ["Affect is a verb."])
        self.assertEqual(result.topics[0].examples, ["Noise can affect sleep."])

    def test_parse_collocations_page(self):
        result = parse_collocations_page(
            """
            <div id="article"><div class="collocations">
              <div class="trans collocationsusuk clickable">
                <span class="POS">n</span><ol><li>a bright rainbow</li><li>the arch of the rainbow</li></ol>
              </div>
            </div></div>
            """,
            word="rainbow",
            url="https://example.test/EnglishCollocations/rainbow",
        )

        self.assertEqual(result.sections[0].part_of_speech, "n")
        self.assertEqual(result.sections[0].phrases, ["a bright rainbow", "the arch of the rainbow"])

    def test_parse_conjugation_page(self):
        result = parse_conjugation_page(
            """
            <h2>run</h2>
            <table class="neoConj active">
              <tr><th scope="col" colspan="2">simple past</th></tr>
              <tr><th scope="row">I</th><td><b>ran</b></td></tr>
              <tr><th scope="row">you</th><td><b>ran</b></td></tr>
            </table>
            """,
            verb="run",
            url="https://example.test/conj/enverbs.aspx?v=run",
        )

        self.assertEqual(result.verb, "run")
        self.assertEqual(result.forms["simple past"], {"I": "ran", "you": "ran"})


if __name__ == "__main__":
    unittest.main()
