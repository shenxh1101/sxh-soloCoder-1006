import os
import re
from pathlib import Path
from typing import List, Tuple, Optional


def read_file(file_path: str) -> List[str]:
    encodings = ["utf-8", "utf-8-sig", "gbk", "gb18030"]
    for enc in encodings:
        try:
            with open(file_path, "r", encoding=enc) as f:
                return f.readlines()
        except UnicodeDecodeError:
            continue
    raise UnicodeDecodeError(
        "utf-8", b"", 0, 1, f"无法解码文件: {file_path}"
    )


def get_manuscript_files(path: str) -> List[str]:
    if os.path.isfile(path):
        return [path]
    if os.path.isdir(path):
        files = []
        for ext in ["*.txt", "*.md", "*.docx"]:
            files.extend(
                str(p) for p in sorted(Path(path).rglob(ext))
            )
        return files
    return []


def extract_chapter_title(line: str) -> Optional[str]:
    patterns = [
        r"^\s*第[一二三四五六七八九十百千万零〇两\d]+[章节部卷]\s*[:：]?\s*(.*)$",
        r"^\s*[Cc][Hh][Aa][Pp][Tt][Ee][Rr]\s*\d+\s*[:：]?\s*(.*)$",
        r"^\s*#+\s*(.+)$",
    ]
    for pattern in patterns:
        match = re.match(pattern, line.strip())
        if match:
            title = match.group(1).strip()
            if title:
                return title
            full_title = line.strip()
            return full_title
    return None


def levenshtein_distance(s1: str, s2: str) -> int:
    if len(s1) < len(s2):
        return levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]


def find_similar_words(word: str, word_list: List[str], max_distance: int = 2) -> List[str]:
    similar = []
    for w in word_list:
        if w == word:
            continue
        dist = levenshtein_distance(word, w)
        if dist <= max_distance:
            similar.append((w, dist))
    similar.sort(key=lambda x: x[1])
    return [w for w, _ in similar]


def parse_date(date_str: str) -> Tuple[Optional[int], Optional[int], Optional[int]]:
    patterns = [
        r"(?:公元)?\s*(\d{1,4})[年\-/.](\d{1,2})[月\-/.](\d{1,2})[日号]?",
        r"(?:公元)?\s*(\d{1,4})[年\-/.](\d{1,2})月",
        r"(\d{1,4})[年\-/.](\d{1,2})[月\-/.](\d{1,2})[日号]?",
        r"(\d{1,4})[年\-/.](\d{1,2})月",
        r"(?:公元)?\s*(\d{1,4})年",
        r"(\d{1,4})年",
        r"第?(\d{1,4})年",
    ]
    for pattern in patterns:
        match = re.search(pattern, date_str)
        if match:
            groups = match.groups()
            num_groups = len(groups)
            year = int(groups[0]) if groups[0] else None
            month = int(groups[1]) if num_groups >= 2 and groups[1] else None
            day = int(groups[2]) if num_groups >= 3 and groups[2] else None
            return year, month, day
    return None, None, None


def get_season(month: Optional[int]) -> Optional[str]:
    if month is None:
        return None
    if month in [3, 4, 5]:
        return "春季"
    if month in [6, 7, 8]:
        return "夏季"
    if month in [9, 10, 11]:
        return "秋季"
    if month in [12, 1, 2]:
        return "冬季"
    return None
