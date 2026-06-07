import json
import os
from pathlib import Path
from typing import Dict, List, Optional
from .models import Character, Term, TimeEvent, Chapter, ScanResult, Issue, Severity


STORAGE_DIR = ".novelcheck"
DATA_FILE = "data.json"


def get_storage_path() -> Path:
    cwd = Path.cwd()
    storage_path = cwd / STORAGE_DIR
    storage_path.mkdir(exist_ok=True)
    return storage_path


def load_data() -> dict:
    storage_path = get_storage_path()
    data_file = storage_path / DATA_FILE
    if data_file.exists():
        with open(data_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "characters": {},
        "terms": {},
        "time_events": [],
        "chapters": [],
        "issues": [],
        "scanned_files": {},
    }


def save_data(data: dict):
    storage_path = get_storage_path()
    data_file = storage_path / DATA_FILE
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def character_to_dict(c: Character) -> dict:
    return {
        "name": c.name,
        "aliases": c.aliases,
        "relationships": c.relationships,
        "first_appearance": c.first_appearance,
        "chapters": c.chapters,
        "appearances": c.appearances,
        "age": c.age,
    }


def dict_to_character(d: dict) -> Character:
    return Character(
        name=d["name"],
        aliases=d.get("aliases", []),
        relationships=d.get("relationships", {}),
        first_appearance=tuple(d["first_appearance"]) if d.get("first_appearance") else None,
        chapters=d.get("chapters", []),
        appearances=[tuple(a) for a in d.get("appearances", [])],
        age=d.get("age"),
    )


def term_to_dict(t: Term) -> dict:
    return {
        "word": t.word,
        "category": t.category,
        "description": t.description,
        "occurrences": t.occurrences,
    }


def dict_to_term(d: dict) -> Term:
    return Term(
        word=d["word"],
        category=d["category"],
        description=d.get("description", ""),
        occurrences=[tuple(o) for o in d.get("occurrences", [])],
    )


def time_event_to_dict(e: TimeEvent) -> dict:
    return {
        "date_str": e.date_str,
        "event": e.event,
        "file": e.file,
        "line": e.line,
        "year": e.year,
        "month": e.month,
        "day": e.day,
        "season": e.season,
        "age_mention": e.age_mention,
    }


def dict_to_time_event(d: dict) -> TimeEvent:
    return TimeEvent(
        date_str=d["date_str"],
        event=d["event"],
        file=d["file"],
        line=d["line"],
        year=d.get("year"),
        month=d.get("month"),
        day=d.get("day"),
        season=d.get("season"),
        age_mention=tuple(d["age_mention"]) if d.get("age_mention") else None,
    )


def chapter_to_dict(c: Chapter) -> dict:
    return {
        "title": c.title,
        "file": c.file,
        "start_line": c.start_line,
        "end_line": c.end_line,
        "is_new": c.is_new,
    }


def dict_to_chapter(d: dict) -> Chapter:
    return Chapter(
        title=d["title"],
        file=d["file"],
        start_line=d["start_line"],
        end_line=d.get("end_line"),
        is_new=d.get("is_new", False),
    )


def issue_to_dict(i: Issue) -> dict:
    return {
        "type": i.type,
        "message": i.message,
        "file": i.file,
        "line": i.line,
        "severity": i.severity.value,
        "suggestion": i.suggestion,
        "context": i.context,
        "is_new": i.is_new,
    }


def dict_to_issue(d: dict) -> Issue:
    return Issue(
        type=d["type"],
        message=d["message"],
        file=d["file"],
        line=d["line"],
        severity=Severity(d["severity"]),
        suggestion=d.get("suggestion", ""),
        context=d.get("context", ""),
        is_new=d.get("is_new", False),
    )


def save_scan_result(result: ScanResult, scanned_files: List[str] = None, baseline_scanned_files: dict = None):
    data = load_data()

    if scanned_files is None:
        scanned_files = []

    scanned_file_set = set(scanned_files)

    all_chapters = [dict_to_chapter(c) for c in data.get("chapters", [])]
    for ch in result.chapters:
        all_chapters.append(ch)

    def get_chapter_for_appearance(file_path, line_num):
        for ch in all_chapters:
            if ch.file == file_path and ch.start_line <= line_num <= (ch.end_line or 999999):
                return ch.title
        return None

    chars_dict = {}
    for name, char in data["characters"].items():
        chars_dict[name] = char
    for name, char in result.characters.items():
        if name in data["characters"]:
            existing = dict_to_character(data["characters"][name])
            existing.aliases = list(set(existing.aliases + char.aliases))
            existing.appearances = [a for a in existing.appearances if a[0] not in scanned_file_set]
            for a in char.appearances:
                if a not in existing.appearances:
                    existing.appearances.append(a)
            if existing.appearances:
                all_appearances = sorted(existing.appearances, key=lambda x: x[1])
                existing.first_appearance = all_appearances[0]
                chapters_set = set()
                for f, l in existing.appearances:
                    ch_title = get_chapter_for_appearance(f, l)
                    if ch_title:
                        chapters_set.add(ch_title)
                existing.chapters = list(chapters_set)
            else:
                existing.first_appearance = None
                existing.chapters = []
            if char.age is not None:
                existing.age = char.age
            for rel, target in char.relationships.items():
                existing.relationships[rel] = target
            chars_dict[name] = character_to_dict(existing)
        else:
            chars_dict[name] = character_to_dict(char)
    
    chars_to_remove = []
    for name, char_dict in chars_dict.items():
        char = dict_to_character(char_dict)
        has_appearances = any(a[0] not in scanned_file_set for a in char.appearances)
        if not has_appearances and name not in result.characters:
            chars_to_remove.append(name)
    for name in chars_to_remove:
        del chars_dict[name]
    data["characters"] = chars_dict

    terms_dict = {}
    for word, term_item in data["terms"].items():
        terms_dict[word] = term_item
    for word, term_item in result.terms.items():
        if word in data["terms"]:
            existing = dict_to_term(data["terms"][word])
            existing.occurrences = [o for o in existing.occurrences if o[0] not in scanned_file_set]
            for o in term_item.occurrences:
                if o not in existing.occurrences:
                    existing.occurrences.append(o)
            if term_item.description:
                existing.description = term_item.description
            terms_dict[word] = term_to_dict(existing)
        else:
            terms_dict[word] = term_to_dict(term_item)
    
    terms_to_remove = []
    for word, term_dict in terms_dict.items():
        term = dict_to_term(term_dict)
        has_occurrences = any(o[0] not in scanned_file_set for o in term.occurrences)
        if not has_occurrences and word not in result.terms:
            terms_to_remove.append(word)
    for word in terms_to_remove:
        del terms_dict[word]
    data["terms"] = terms_dict

    data["time_events"] = [e for e in data["time_events"] if dict_to_time_event(e).file not in scanned_file_set]
    for event in result.time_events:
        data["time_events"].append(time_event_to_dict(event))

    data["chapters"] = [c for c in data["chapters"] if dict_to_chapter(c).file not in scanned_file_set]
    for ch in result.chapters:
        data["chapters"].append(chapter_to_dict(ch))

    data["issues"] = [i for i in data["issues"] if dict_to_issue(i).file not in scanned_file_set]
    for issue in result.issues:
        data["issues"].append(issue_to_dict(issue))

    save_data(data)


def get_scan_result() -> ScanResult:
    data = load_data()
    result = ScanResult()

    for name, char_dict in data["characters"].items():
        result.characters[name] = dict_to_character(char_dict)

    for word, term_dict in data["terms"].items():
        result.terms[word] = dict_to_term(term_dict)

    result.time_events = [dict_to_time_event(e) for e in data["time_events"]]
    result.chapters = [dict_to_chapter(c) for c in data["chapters"]]
    result.issues = [dict_to_issue(i) for i in data["issues"]]

    return result


def mark_new_chapters(new_chapter_titles: List[str]):
    data = load_data()
    chapters = [dict_to_chapter(c) for c in data["chapters"]]
    for ch in chapters:
        ch.is_new = ch.title in new_chapter_titles
    data["chapters"] = [chapter_to_dict(c) for c in chapters]
    save_data(data)


def get_scanned_files() -> Dict[str, int]:
    data = load_data()
    return data.get("scanned_files", {})


def set_scanned_file(file_path: str, line_count: int):
    data = load_data()
    if "scanned_files" not in data:
        data["scanned_files"] = {}
    data["scanned_files"][file_path] = line_count
    save_data(data)


def clear_file_data(deleted_files: List[str]):
    data = load_data()
    deleted_file_set = set(deleted_files)

    for name, char_dict in list(data["characters"].items()):
        char = dict_to_character(char_dict)
        char.appearances = [a for a in char.appearances if a[0] not in deleted_file_set]
        filtered_chapters = []
        for c in char.chapters:
            if isinstance(c, tuple):
                if c[0] not in deleted_file_set:
                    filtered_chapters.append(c)
            elif isinstance(c, str):
                chapter_found = False
                for ch in data["chapters"]:
                    chapter = dict_to_chapter(ch)
                    if chapter.title == c and chapter.file in deleted_file_set:
                        chapter_found = True
                        break
                if not chapter_found:
                    filtered_chapters.append(c)
            else:
                filtered_chapters.append(c)
        char.chapters = filtered_chapters
        if not char.appearances:
            del data["characters"][name]
        else:
            data["characters"][name] = character_to_dict(char)

    for word, term_dict in list(data["terms"].items()):
        term = dict_to_term(term_dict)
        term.occurrences = [o for o in term.occurrences if o[0] not in deleted_file_set]
        if not term.occurrences:
            del data["terms"][word]
        else:
            data["terms"][word] = term_to_dict(term)

    data["time_events"] = [e for e in data["time_events"] if dict_to_time_event(e).file not in deleted_file_set]
    data["chapters"] = [c for c in data["chapters"] if dict_to_chapter(c).file not in deleted_file_set]
    data["issues"] = [i for i in data["issues"] if dict_to_issue(i).file not in deleted_file_set]

    for f in deleted_files:
        if f in data.get("scanned_files", {}):
            del data["scanned_files"][f]

    save_data(data)
