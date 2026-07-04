from __future__ import annotations

import ast
import copy
import re
from typing import Iterable, List, Optional
from urllib.parse import quote, urljoin

import requests
from lxml import html
from lxml.html import HtmlElement

from .exceptions import WordReferenceHTTPError, WordReferenceParseError
from .models import (
    CollocationResult,
    CollocationSection,
    ConjugationResult,
    Definition,
    DefinitionEntry,
    DefinitionResult,
    Pronunciation,
    SynonymResult,
    TranslationEntry,
    TranslationExample,
    TranslationSection,
    TranslationTarget,
    UsageResult,
    UsageTopic,
    WordReferenceResult,
)

BASE_URL = "https://www.wordreference.com"
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)


class WordReferenceClient:
    def __init__(
        self,
        *,
        base_url: str = BASE_URL,
        timeout: float = 20.0,
        session: Optional[requests.Session] = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers["User-Agent"] = self.session.headers.get("User-Agent") or DEFAULT_USER_AGENT
        if self.session.headers["User-Agent"].startswith("python-requests/"):
            self.session.headers["User-Agent"] = DEFAULT_USER_AGENT
        self.session.cookies.set("nginx_wr_human", "1")

    def translate(self, word: str, from_language: str = "en", to_language: str = "es") -> WordReferenceResult:
        word = self._clean_word(word)
        from_language = from_language.strip().lower()
        to_language = to_language.strip().lower()
        if not from_language or not to_language:
            raise ValueError("from_language and to_language must not be empty")

        response = self._get(self.translation_url(word, from_language, to_language))

        return parse_translation_page(
            response.text,
            from_language=from_language,
            to_language=to_language,
            url=response.url,
            base_url=self.base_url,
        )

    def definition(self, word: str) -> DefinitionResult:
        response = self._get(self.definition_url(word))
        return parse_definition_page(response.text, word=self._clean_word(word), url=response.url, base_url=self.base_url)

    def synonyms(self, word: str) -> SynonymResult:
        response = self._get(self.synonyms_url(word))
        return parse_synonyms_page(response.text, word=self._clean_word(word), url=response.url, base_url=self.base_url)

    def usage(self, word: str) -> UsageResult:
        response = self._get(self.usage_url(word), allow_not_found=True)
        return parse_usage_page(response.text, word=self._clean_word(word), url=response.url)

    def collocations(self, word: str) -> CollocationResult:
        response = self._get(self.collocations_url(word))
        return parse_collocations_page(response.text, word=self._clean_word(word), url=response.url, base_url=self.base_url)

    def conjugation(self, verb: str) -> ConjugationResult:
        response = self._get(self.conjugation_url(verb))
        return parse_conjugation_page(response.text, verb=self._clean_word(verb), url=response.url)

    def translation_url(self, word: str, from_language: str = "en", to_language: str = "es") -> str:
        dictionary = f"{from_language.strip().lower()}{to_language.strip().lower()}"
        return self._word_url(dictionary, word)

    def definition_url(self, word: str) -> str:
        return self._word_url("definition", word)

    def synonyms_url(self, word: str) -> str:
        return self._word_url("synonyms", word)

    def usage_url(self, word: str) -> str:
        return self._word_url("EnglishUsage", word)

    def collocations_url(self, word: str) -> str:
        return self._word_url("EnglishCollocations", word)

    def conjugation_url(self, verb: str) -> str:
        return f"{self.base_url}/conj/enverbs.aspx?v={quote(self._clean_word(verb))}"

    def _url(self, word: str, from_language: str, to_language: str) -> str:
        return self.translation_url(word, from_language, to_language)

    def _word_url(self, path: str, word: str) -> str:
        return f"{self.base_url}/{path}/{quote(self._clean_word(word))}"

    def _clean_word(self, word: str) -> str:
        word = word.strip()
        if not word:
            raise ValueError("word must not be empty")
        return word

    def _get(self, url: str, *, allow_not_found: bool = False) -> requests.Response:
        response = self.session.get(url, timeout=self.timeout)
        if response.status_code == 418:
            self.session.cookies.set("nginx_wr_human", "1")
            response = self.session.get(url, timeout=self.timeout)
        if not response.ok and not (allow_not_found and response.status_code == 404):
            raise WordReferenceHTTPError(f"WordReference returned HTTP {response.status_code} for {url}")
        return response


def translate(word: str, from_language: str = "en", to_language: str = "es") -> WordReferenceResult:
    return WordReferenceClient().translate(word, from_language, to_language)


def definition(word: str) -> DefinitionResult:
    return WordReferenceClient().definition(word)


def synonyms(word: str) -> SynonymResult:
    return WordReferenceClient().synonyms(word)


def usage(word: str) -> UsageResult:
    return WordReferenceClient().usage(word)


def collocations(word: str) -> CollocationResult:
    return WordReferenceClient().collocations(word)


def conjugation(verb: str) -> ConjugationResult:
    return WordReferenceClient().conjugation(verb)


def parse_translation_page(
    markup: str,
    *,
    from_language: str,
    to_language: str,
    url: str,
    base_url: str = BASE_URL,
) -> WordReferenceResult:
    document = _document(markup)

    word = _first_text(
        document.xpath(
            "//*[self::h1 or self::h2 or self::h3][contains(concat(' ', normalize-space(@class), ' '), ' headerWord ')]"
        )
    )
    if not word:
        word = _first_text(document.xpath("//*[@id='articleHead']//*[self::h1 or self::h2 or self::h3]"))

    return WordReferenceResult(
        word=word,
        from_language=from_language,
        to_language=to_language,
        url=url,
        pronunciations=_parse_pronunciations(document),
        audio=_parse_audio(markup, base_url),
        sections=_parse_sections(document),
    )


def parse_definition_page(markup: str, *, word: str, url: str, base_url: str = BASE_URL) -> DefinitionResult:
    document = _document(markup)
    entries: List[DefinitionEntry] = []
    for node in document.xpath("//*[@id='article']//div[contains(concat(' ', normalize-space(@class), ' '), ' entryRH ')]"):
        headword = _first_text(node.xpath(".//*[contains(concat(' ', normalize-space(@class), ' '), ' rh_me ')]"))
        pronunciations = [
            _normalize("".join(pron.xpath("./text()")))
            for pron in node.xpath(".//*[contains(concat(' ', normalize-space(@class), ' '), ' rh_pron ')]")
        ]
        definitions: List[Definition] = []
        current_pos = ""
        for child in node.iter():
            classes = set((child.get("class") or "").split())
            if "rh_pos" in classes or "rh_empos" in classes:
                current_pos = _normalize(child.text_content())
            if child.tag == "li":
                definition_node = _first(
                    child.xpath(".//*[contains(concat(' ', normalize-space(@class), ' '), ' rh_def ')]")
                )
                if definition_node is None:
                    continue
                examples = [
                    _normalize(example.text_content())
                    for example in definition_node.xpath(".//*[contains(concat(' ', normalize-space(@class), ' '), ' rh_ex ')]")
                ]
                text = _text_without(definition_node, ["span"])
                if not text:
                    text = _normalize(definition_node.text_content())
                    for example in examples:
                        text = text.replace(example, "").strip()
                definitions.append(Definition(text=text.rstrip(":; "), part_of_speech=current_pos, examples=examples))
        if headword or definitions:
            entries.append(DefinitionEntry(headword=headword or word, pronunciations=pronunciations, definitions=definitions))

    return DefinitionResult(
        word=word,
        url=url,
        entries=entries,
        pronunciations=_parse_pronunciations(document),
        audio=_parse_audio(markup, base_url),
    )


def parse_synonyms_page(markup: str, *, word: str, url: str, base_url: str = BASE_URL) -> SynonymResult:
    document = _document(markup)
    synonyms: List[str] = []
    for block in document.xpath("//*[@id='article']//div[contains(concat(' ', normalize-space(@class), ' '), ' engthes ')]"):
        for span in block.xpath(".//span[not(ancestor::a)]"):
            text = _normalize(span.text_content())
            if text and text not in synonyms:
                synonyms.append(text)
    related_terms = [
        _normalize(link.text_content())
        for link in document.xpath("//*[@id='article']//div[contains(concat(' ', normalize-space(@class), ' '), ' FTlist ')]//a")
        if _normalize(link.text_content())
    ]
    return SynonymResult(
        word=word,
        url=url,
        synonyms=synonyms,
        related_terms=related_terms,
        pronunciations=_parse_pronunciations(document),
        audio=_parse_audio(markup, base_url),
    )


def parse_usage_page(markup: str, *, word: str, url: str) -> UsageResult:
    document = _document(markup)
    title = _first_text(document.xpath("//*[@id='article']//div[contains(concat(' ', normalize-space(@class), ' '), ' hwData ')]"))
    topics: List[UsageTopic] = []
    current: Optional[UsageTopic] = None
    entries = document.xpath("//*[@id='article']//div[contains(concat(' ', normalize-space(@class), ' '), ' entryEU ')]")
    if not entries:
        entries = document.xpath("//*[@id='article']//div[contains(concat(' ', normalize-space(@class), ' '), ' entry ')]")
    for entry in entries:
        content_nodes = entry.xpath(
            ".//*[contains(concat(' ', normalize-space(@class), ' '), ' hwData ') "
            "or contains(concat(' ', normalize-space(@class), ' '), ' SBHD ') "
            "or contains(concat(' ', normalize-space(@class), ' '), ' DEFN ') "
            "or contains(concat(' ', normalize-space(@class), ' '), ' BOXW ') "
            "or contains(concat(' ', normalize-space(@class), ' '), ' EGPH ')]"
        )
        for child in content_nodes:
            classes = set((child.get("class") or "").split())
            text = _normalize(child.text_content())
            if not text:
                continue
            if "hwData" in classes:
                title = text
            elif "SBHD" in classes:
                current = UsageTopic(heading=text)
                topics.append(current)
            elif "DEFN" in classes or "BOXW" in classes:
                if current is None:
                    current = UsageTopic(heading=title or word)
                    topics.append(current)
                current.notes.append(text)
            elif "EGPH" in classes:
                if current is None:
                    current = UsageTopic(heading=title or word)
                    topics.append(current)
                current.examples.append(text)
    return UsageResult(word=word, url=url, title=title or word, topics=topics)


def parse_collocations_page(markup: str, *, word: str, url: str, base_url: str = BASE_URL) -> CollocationResult:
    document = _document(markup)
    sections: List[CollocationSection] = []
    for block in document.xpath("//*[@id='article']//div[contains(concat(' ', normalize-space(@class), ' '), ' collocationsusuk ')]"):
        current_pos = ""
        for child in block.iterchildren():
            classes = set((child.get("class") or "").split())
            if "POS" in classes:
                current_pos = _normalize(child.text_content())
            elif child.tag in {"ol", "ul"}:
                phrases = [_normalize(item.text_content()) for item in child.xpath("./li") if _normalize(item.text_content())]
                if phrases:
                    sections.append(CollocationSection(part_of_speech=current_pos, phrases=phrases))
    return CollocationResult(
        word=word,
        url=url,
        sections=sections,
        pronunciations=_parse_pronunciations(document),
        audio=_parse_audio(markup, base_url),
    )


def parse_conjugation_page(markup: str, *, verb: str, url: str) -> ConjugationResult:
    document = _document(markup)
    forms = {}
    for table in document.xpath("//table[contains(concat(' ', normalize-space(@class), ' '), ' neoConj ')]"):
        tense = _clean_tense(_first_text(table.xpath(".//th[@scope='col']")))
        if not tense:
            continue
        rows = {}
        for row in table.xpath(".//tr[th[@scope='row'] and td]"):
            subject = _first_text(row.xpath("./th[@scope='row']"))
            form = _first_text(row.xpath("./td"))
            if subject and form:
                rows[subject] = form
        if rows:
            forms[tense] = rows
    page_verb = _first_text(document.xpath("//h2|//h1")) or verb
    return ConjugationResult(verb=page_verb, url=url, forms=forms)


def _parse_pronunciations(document: HtmlElement) -> List[Pronunciation]:
    pronunciations: List[Pronunciation] = []
    nodes = document.xpath(
        "//*[@id='pronunciation_widget']//*[contains(concat(' ', normalize-space(@class), ' '), ' pronWR ') "
        "or contains(concat(' ', normalize-space(@class), ' '), ' pronRH ')]"
    )
    for node in nodes:
        value = _normalize("".join(node.xpath("./text()"))).strip(" ,")
        if not value:
            continue
        label_node = node.xpath("preceding-sibling::*[contains(concat(' ', normalize-space(@class), ' '), ' pronWidget ')][1]")
        label = _normalize("".join(label_node[0].xpath("./text()"))) if label_node else ""
        pronunciations.append(Pronunciation(label=label.strip(": "), value=value))
    return pronunciations


def _parse_audio(markup: str, base_url: str) -> List[str]:
    match = re.search(r"window\.audioFiles\s*=\s*(\[[^\]]*\])", markup)
    if match:
        try:
            return [urljoin(base_url, item) for item in ast.literal_eval(match.group(1))]
        except (SyntaxError, ValueError):
            pass

    document = html.fromstring(markup)
    return [
        urljoin(base_url, source)
        for source in document.xpath("//*[@id='listen_widget']//audio//source/@src")
        if source
    ]


def _parse_sections(document: HtmlElement) -> List[TranslationSection]:
    sections: List[TranslationSection] = []
    tables = document.xpath("//table[contains(concat(' ', normalize-space(@class), ' '), ' WRD ')]")

    for table in tables:
        title = ""
        entries: List[TranslationEntry] = []
        current_entry: Optional[TranslationEntry] = None

        for row in table.xpath(".//tr"):
            row_classes = set((row.get("class") or "").split())
            if "wrtopsection" in row_classes:
                title = _section_title(row)
                continue
            if not ({"odd", "even"} & row_classes):
                continue

            if _has_class(row, "FrEx"):
                current_entry = _append_source_example(current_entry, entries, _text_by_class(row, "FrEx"))
                continue
            if _has_class(row, "ToEx"):
                current_entry = _append_target_example(current_entry, entries, _text_by_class(row, "ToEx"))
                continue

            if row.get("id") and row.xpath(".//*[contains(concat(' ', normalize-space(@class), ' '), ' FrWrd ')]"):
                current_entry = _parse_entry(row)
                entries.append(current_entry)
                continue

            target = _parse_target(row)
            if target and current_entry is not None:
                current_entry.targets.append(target)

        if title or entries:
            sections.append(TranslationSection(title=title, entries=entries))

    return sections


def _parse_entry(row: HtmlElement) -> TranslationEntry:
    source_cell = _first(row.xpath(".//*[contains(concat(' ', normalize-space(@class), ' '), ' FrWrd ')]"))
    sense_cell = _sense_cell(row)

    return TranslationEntry(
        source=_source_text(source_cell) if source_cell is not None else "",
        source_part_of_speech=_part_of_speech(source_cell),
        sense=_clean_cell_text(sense_cell) if sense_cell is not None else "",
        targets=[target] if (target := _parse_target(row)) else [],
        examples=[],
    )


def _parse_target(row: HtmlElement) -> Optional[TranslationTarget]:
    target_cell = _first(row.xpath(".//*[contains(concat(' ', normalize-space(@class), ' '), ' ToWrd ')]"))
    if target_cell is None:
        return None
    text = _text_without(target_cell, ["em"])
    part_of_speech = _part_of_speech(target_cell)
    if not text and not part_of_speech:
        return None
    return TranslationTarget(text=text, part_of_speech=part_of_speech)


def _source_text(cell: Optional[HtmlElement]) -> str:
    if cell is None:
        return ""
    strong = _first(cell.xpath(".//strong"))
    return _normalize(strong.text_content()) if strong is not None else _text_without(cell, ["em"])


def _section_title(row: HtmlElement) -> str:
    titled = _first(row.xpath(".//*[@title]/@title"))
    return _normalize(titled or row.text_content())


def _sense_cell(row: HtmlElement) -> Optional[HtmlElement]:
    cells = row.xpath("./td")
    for cell in cells:
        class_name = cell.get("class") or ""
        if "FrWrd" not in class_name and "ToWrd" not in class_name:
            return cell
    return None


def _part_of_speech(cell: Optional[HtmlElement]) -> str:
    if cell is None:
        return ""
    return _normalize(" ".join(em.text_content() for em in cell.xpath(".//em")))


def _clean_cell_text(cell: HtmlElement) -> str:
    return _normalize(cell.text_content()).strip("() ")


def _text_without(element: HtmlElement, tag_names: Iterable[str]) -> str:
    cloned = copy.deepcopy(element)
    for tag_name in tag_names:
        for node in cloned.xpath(f".//{tag_name}"):
            parent = node.getparent()
            if parent is not None:
                parent.remove(node)
    return _normalize(cloned.text_content()).strip()


def _append_source_example(
    current_entry: Optional[TranslationEntry],
    entries: List[TranslationEntry],
    source: str,
) -> Optional[TranslationEntry]:
    if current_entry is None:
        return None
    current_entry.examples.append(TranslationExample(source=source))
    return current_entry


def _append_target_example(
    current_entry: Optional[TranslationEntry],
    entries: List[TranslationEntry],
    target: str,
) -> Optional[TranslationEntry]:
    if current_entry is None:
        return None
    if current_entry.examples and not current_entry.examples[-1].target:
        previous = current_entry.examples[-1]
        current_entry.examples[-1] = TranslationExample(source=previous.source, target=target)
    else:
        current_entry.examples.append(TranslationExample(target=target))
    return current_entry


def _has_class(element: HtmlElement, class_name: str) -> bool:
    return bool(element.xpath(f".//*[contains(concat(' ', normalize-space(@class), ' '), ' {class_name} ')]"))


def _text_by_class(element: HtmlElement, class_name: str) -> str:
    return _first_text(element.xpath(f".//*[contains(concat(' ', normalize-space(@class), ' '), ' {class_name} ')]"))


def _first(items):
    return items[0] if items else None


def _first_text(items) -> str:
    first = _first(items)
    if first is None:
        return ""
    return _normalize(first if isinstance(first, str) else first.text_content())


def _normalize(value: str) -> str:
    return " ".join(value.replace("\xa0", " ").split())


def _clean_tense(value: str) -> str:
    return _normalize(value.replace("ⓘ", ""))


def _document(markup: str) -> HtmlElement:
    try:
        return html.fromstring(markup)
    except Exception as exc:  # pragma: no cover - lxml exception types vary by version
        raise WordReferenceParseError("Could not parse WordReference HTML") from exc
