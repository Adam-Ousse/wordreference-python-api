class WordReferenceError(Exception):
    """Base exception for WordReference client errors."""


class WordReferenceHTTPError(WordReferenceError):
    """Raised when WordReference returns an unexpected HTTP response."""


class WordReferenceParseError(WordReferenceError):
    """Raised when a WordReference page cannot be parsed."""
