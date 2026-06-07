from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class Character:
    name: str
    aliases: List[str] = field(default_factory=list)
    relationships: Dict[str, str] = field(default_factory=dict)
    first_appearance: Optional[Tuple[str, int]] = None
    chapters: List[str] = field(default_factory=list)
    appearances: List[Tuple[str, int]] = field(default_factory=list)
    age: Optional[int] = None


@dataclass
class Term:
    word: str
    category: str
    description: str = ""
    occurrences: List[Tuple[str, int]] = field(default_factory=list)


@dataclass
class TimeEvent:
    date_str: str
    event: str
    file: str
    line: int
    year: Optional[int] = None
    month: Optional[int] = None
    day: Optional[int] = None
    season: Optional[str] = None
    age_mention: Optional[Tuple[str, int]] = None


@dataclass
class Chapter:
    title: str
    file: str
    start_line: int
    end_line: Optional[int] = None
    is_new: bool = False


@dataclass
class Issue:
    type: str
    message: str
    file: str
    line: int
    severity: Severity
    suggestion: str = ""
    context: str = ""
    is_new: bool = False


@dataclass
class ScanResult:
    characters: Dict[str, Character] = field(default_factory=dict)
    terms: Dict[str, Term] = field(default_factory=dict)
    time_events: List[TimeEvent] = field(default_factory=list)
    chapters: List[Chapter] = field(default_factory=list)
    issues: List[Issue] = field(default_factory=list)
