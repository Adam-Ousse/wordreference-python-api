from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class Pronunciation:
    label: str
    value: str


@dataclass(frozen=True)
class TranslationTarget:
    text: str
    part_of_speech: str = ""


@dataclass(frozen=True)
class TranslationExample:
    source: str = ""
    target: str = ""


@dataclass(frozen=True)
class TranslationEntry:
    source: str
    source_part_of_speech: str = ""
    sense: str = ""
    targets: List[TranslationTarget] = field(default_factory=list)
    examples: List[TranslationExample] = field(default_factory=list)


@dataclass(frozen=True)
class TranslationSection:
    title: str
    entries: List[TranslationEntry] = field(default_factory=list)


@dataclass(frozen=True)
class WordReferenceResult:
    word: str
    from_language: str
    to_language: str
    url: str
    pronunciations: List[Pronunciation] = field(default_factory=list)
    audio: List[str] = field(default_factory=list)
    sections: List[TranslationSection] = field(default_factory=list)

    @property
    def pronunciation(self) -> Optional[str]:
        return self.pronunciations[0].value if self.pronunciations else None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Definition:
    text: str
    part_of_speech: str = ""
    examples: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class DefinitionEntry:
    headword: str
    pronunciations: List[str] = field(default_factory=list)
    definitions: List[Definition] = field(default_factory=list)


@dataclass(frozen=True)
class DefinitionResult:
    word: str
    url: str
    entries: List[DefinitionEntry] = field(default_factory=list)
    pronunciations: List[Pronunciation] = field(default_factory=list)
    audio: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class SynonymResult:
    word: str
    url: str
    synonyms: List[str] = field(default_factory=list)
    related_terms: List[str] = field(default_factory=list)
    pronunciations: List[Pronunciation] = field(default_factory=list)
    audio: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class UsageTopic:
    heading: str
    notes: List[str] = field(default_factory=list)
    examples: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class UsageResult:
    word: str
    url: str
    title: str = ""
    topics: List[UsageTopic] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CollocationSection:
    part_of_speech: str
    phrases: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CollocationResult:
    word: str
    url: str
    sections: List[CollocationSection] = field(default_factory=list)
    pronunciations: List[Pronunciation] = field(default_factory=list)
    audio: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ConjugationResult:
    verb: str
    url: str
    forms: Dict[str, Dict[str, str]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
