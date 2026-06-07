import re
import os
from typing import Dict, List, Tuple, Optional
from .models import Character, Term, TimeEvent, Chapter, ScanResult, Issue, Severity
from .utils import read_file, get_manuscript_files, extract_chapter_title, parse_date, get_season
from .storage import get_scanned_files, set_scanned_file, load_data, save_data


NAME_PREFIXES = ["小", "大", "老", "阿", "某", "先", "小", "少", "公", "婆", "爷", "奶", "哥", "姐", "弟", "妹", "叔", "伯", "婶", "姨", "舅", "姑"]
HONORIFICS = ["先生", "小姐", "夫人", "太太", "公子", "姑娘", "大侠", "少侠", "前辈", "师伯", "师叔", "师兄", "师弟", "师姐", "师妹", "陛下", "殿下", "将军", "丞相", "大人", "公子", "公主"]
RELATION_PATTERNS = [
    (r"([\u4e00-\u9fa5]{2,4})是([\u4e00-\u9fa5]{2,4})的(父亲|母亲|儿子|女儿|哥哥|弟弟|姐姐|妹妹|师父|徒弟|丈夫|妻子|朋友|敌人|上级|下级)", "关系"),
    (r"([\u4e00-\u9fa5]{2,4})和([\u4e00-\u9fa5]{2,4})是(夫妻|父子|母女|兄弟|姐妹|师徒|朋友)", "相互关系"),
]
TIME_PATTERNS = [
    r"(?:公元)\s*(\d{2,4})年(\d{1,2})月(\d{1,2})[日号]?",
    r"(?:公元)\s*(\d{2,4})年(\d{1,2})月",
    r"(?:公元)\s*(\d{2,4})年",
    r"(?<!\d)(\d{2,4})年(\d{1,2})月(\d{1,2})[日号]?",
    r"(?<!\d)(\d{2,4})年(\d{1,2})月",
    r"(?<!\d)(\d{3,4})年",
    r"第([一二三四五六七八九十百千]+)年",
    r"([春夏秋冬])季",
    r"([春夏秋冬])天",
    r"([一二三四五六七八九十]+)月(\d{1,2})[日号]",
    r"([今去明前])年",
    r"([今去明前])天",
    r"(\d+)年前",
    r"(\d+)年后",
]
AGE_PATTERN = r"(?<![\u4e00-\u9fa5])([\u4e00-\u9fa5]{2,3})(?:今年|年仅|才|已经)?\s*(\d+)\s*岁"
PLACE_KEYWORDS = ["城", "镇", "村", "山", "河", "江", "湖", "海", "峰", "岭", "谷", "洞", "府", "殿", "宫", "阁", "楼", "堂", "院", "庄", "寨", "岛", "州", "郡", "国", "域", "界"]
ITEM_KEYWORDS = ["剑", "刀", "枪", "棍", "杖", "鞭", "针", "线", "丹", "药", "符", "阵", "宝", "珠", "玉", "晶", "石", "典", "经", "谱", "图", "录", "卷", "册", "牌", "令", "印", "戒", "环", "佩", "饰", "衣", "甲", "盔", "靴", "帽", "伞", "扇", "琴", "棋", "书", "画"]


def find_chinese_names(text: str) -> List[str]:
    patterns = [
        r"[\u4e00-\u9fa5]{2,3}(?=\s*说[：:])",
        r'(?<=[:：]["\'\u201c\u201d])[\u4e00-\u9fa5]{2,3}(?=[，。！？])',
        r"[\u4e00-\u9fa5]{2,3}(?=\s*道[：:])",
        r"[\u4e00-\u9fa5]{2,3}(?=\s*喊道)",
        r"[\u4e00-\u9fa5]{2,3}(?=\s*问道)",
        r"[\u4e00-\u9fa5]{2,3}(?=\s*答道)",
    ]
    names = []
    for pattern in patterns:
        matches = re.findall(pattern, text)
        names.extend(matches)
    return list(set(names))


def find_relation_patterns(text: str) -> List[Tuple[str, str, str]]:
    relations = []
    for pattern, rel_type in RELATION_PATTERNS:
        matches = re.findall(pattern, text)
        for m in matches:
            if rel_type == "关系":
                name1, name2, rel = m
                relations.append((name1, rel, name2))
            else:
                name1, name2, rel = m
                relations.append((name1, rel, name2))
                relations.append((name2, rel, name1))
    return relations


def find_time_events(text: str, file: str, line: int) -> List[TimeEvent]:
    all_events = []
    season_match = re.search(r"正值([春夏秋冬])季", text)
    explicit_season = None
    if season_match:
        explicit_season = season_match.group(1) + "季"

    for pattern in TIME_PATTERNS:
        matches = re.finditer(pattern, text)
        for match in matches:
            date_str = match.group(0)
            year, month, day = parse_date(date_str)
            if year is None and month is None and day is None:
                continue
            calculated_season = get_season(month)
            season = explicit_season or calculated_season
            all_events.append(TimeEvent(
                date_str=date_str,
                event=text.strip()[:100],
                file=file,
                line=line,
                year=year,
                month=month,
                day=day,
                season=season,
            ))

    if not all_events:
        return []

    best = {}
    for e in all_events:
        key = (e.year, e.line)
        if key not in best:
            best[key] = e
        else:
            curr = best[key]
            curr_score = (1 if curr.day else 0) + (1 if curr.month else 0)
            new_score = (1 if e.day else 0) + (1 if e.month else 0)
            if new_score > curr_score:
                best[key] = e

    return list(best.values())


def find_age_mentions(text: str, file: str, line: int) -> List[Tuple[str, int, int]]:
    matches = re.finditer(AGE_PATTERN, text)
    results = []
    for m in matches:
        name = m.group(1)
        age = int(m.group(2))
        results.append((name, age, line))
    return results


def find_places(text: str) -> List[str]:
    places = []
    for kw in PLACE_KEYWORDS:
        pattern = r"[\u4e00-\u9fa5]{2,4}" + re.escape(kw)
        matches = re.findall(pattern, text)
        places.extend(matches)
    return list(set(places))


def find_items(text: str) -> List[str]:
    items = []
    for kw in ITEM_KEYWORDS:
        pattern = r"[\u4e00-\u9fa5]{2,4}" + re.escape(kw)
        matches = re.findall(pattern, text)
        items.extend(matches)
    return list(set(items))


def detect_name_variations(names: List[str], text: str, file: str, line: int, issues: List[Issue], seen: set, previous_lines: int = 0):
    unique_names = list(set(names))
    is_new_line = line > previous_lines
    for name in unique_names:
        if len(name) >= 2:
            for prefix in NAME_PREFIXES:
                variant = prefix + name[1:]
                if variant in text and variant != name:
                    key = (name, variant)
                    if key in seen:
                        continue
                    seen.add(key)
                    issues.append(Issue(
                        type="称谓变化",
                        message=f"发现可能的称谓变体: '{name}' vs '{variant}'",
                        file=file,
                        line=line,
                        severity=Severity.WARNING,
                        suggestion=f"确认 '{variant}' 是否是 '{name}' 的别名，如果是请使用 role --add-alias 添加",
                        context=text.strip()[:50],
                        is_new=is_new_line,
                    ))
            for honor in HONORIFICS:
                variant = name + honor
                if variant in text:
                    key = (name, variant)
                    if key in seen:
                        continue
                    seen.add(key)
                    issues.append(Issue(
                        type="称谓变化",
                        message=f"发现带尊称的称谓: '{name}' -> '{variant}'",
                        file=file,
                        line=line,
                        severity=Severity.INFO,
                        suggestion=f"确认 '{variant}' 是否指代 '{name}'",
                        context=text.strip()[:50],
                        is_new=is_new_line,
                    ))


def scan_file(file_path: str, result: ScanResult, existing_data: dict, new_only: bool = False, start_line: int = 0):
    lines = read_file(file_path)
    file_name = os.path.basename(file_path)

    scanned_files = get_scanned_files()
    previous_lines = scanned_files.get(file_path, 0)

    if new_only and previous_lines > 0:
        start_line = previous_lines

    current_chapter = None
    chapter_start_line = 0
    last_date_event = None

    all_names = list(existing_data.get("characters", {}).keys())
    all_terms = list(existing_data.get("terms", {}).keys())
    name_variation_seen = set()

    for line_idx, line in enumerate(lines):
        if line_idx < start_line:
            continue

        line_num = line_idx + 1
        stripped = line.strip()

        chapter_title = extract_chapter_title(line)
        if chapter_title:
            if current_chapter:
                current_chapter.end_line = line_idx
                result.chapters.append(current_chapter)
            current_chapter = Chapter(
                title=chapter_title,
                file=file_path,
                start_line=line_num,
                is_new=(line_idx >= previous_lines),
            )
            chapter_start_line = line_num
            continue

        if current_chapter:
            current_chapter_title = current_chapter.title
        else:
            current_chapter_title = "无章节"

        names = find_chinese_names(line)
        for name in names:
            if name not in result.characters:
                result.characters[name] = Character(name=name)
            char = result.characters[name]
            appearance = (file_path, line_num)
            if appearance not in char.appearances:
                char.appearances.append(appearance)
            if not char.first_appearance:
                char.first_appearance = appearance
            if current_chapter_title not in char.chapters:
                char.chapters.append(current_chapter_title)

        relations = find_relation_patterns(line)
        for name1, rel, name2 in relations:
            for name in [name1, name2]:
                if name not in result.characters:
                    result.characters[name] = Character(name=name)
            if name1 in result.characters:
                result.characters[name1].relationships[rel] = name2
            if name2 in result.characters:
                reverse_rel = {
                    "父亲": "女儿" if "女" in rel else "儿子",
                    "母亲": "女儿" if "女" in rel else "儿子",
                    "儿子": "父亲" if "父" in rel else "母亲",
                    "女儿": "父亲" if "父" in rel else "母亲",
                    "哥哥": "妹妹" if "妹" in rel else "弟弟",
                    "弟弟": "哥哥",
                    "姐姐": "妹妹" if "妹" in rel else "弟弟",
                    "妹妹": "姐姐",
                    "师父": "徒弟",
                    "徒弟": "师父",
                    "丈夫": "妻子",
                    "妻子": "丈夫",
                }.get(rel, rel)
                result.characters[name2].relationships[reverse_rel] = name1

        age_mentions = find_age_mentions(line, file_path, line_num)
        is_new_line = line_idx >= previous_lines
        for name, age, ln in age_mentions:
            if name in result.characters:
                if result.characters[name].age is not None and result.characters[name].age != age:
                    result.issues.append(Issue(
                        type="年龄矛盾",
                        message=f"角色 '{name}' 年龄前后不一致: {result.characters[name].age}岁 vs {age}岁",
                        file=file_path,
                        line=ln,
                        severity=Severity.ERROR,
                        suggestion=f"请核对 '{name}' 的正确年龄",
                        context=line.strip()[:50],
                        is_new=is_new_line,
                    ))
                else:
                    result.characters[name].age = age

            has_date_on_line = False
            for event in find_time_events(line, file_path, ln):
                if event.year is not None:
                    has_date_on_line = True
                    event.age_mention = (name, age)
                    result.time_events.append(event)

            if not has_date_on_line and last_date_event and last_date_event.year is not None:
                from copy import deepcopy
                linked_event = deepcopy(last_date_event)
                linked_event.age_mention = (name, age)
                linked_event.event = line.strip()[:100]
                linked_event.line = ln
                result.time_events.append(linked_event)

        time_events = find_time_events(line, file_path, line_num)
        for event in time_events:
            if event.year is not None:
                if last_date_event is None or event.line >= last_date_event.line:
                    last_date_event = event
            if not any(e.date_str == event.date_str and e.line == event.line for e in result.time_events):
                result.time_events.append(event)

        places = find_places(line)
        for place in places:
            if place not in result.terms:
                result.terms[place] = Term(word=place, category="地名")
            term = result.terms[place]
            occurrence = (file_path, line_num)
            if occurrence not in term.occurrences:
                term.occurrences.append(occurrence)

        items = find_items(line)
        for item in items:
            if item not in result.terms:
                result.terms[item] = Term(word=item, category="道具")
            term = result.terms[item]
            occurrence = (file_path, line_num)
            if occurrence not in term.occurrences:
                term.occurrences.append(occurrence)

        detect_name_variations(list(result.characters.keys()) + all_names, line, file_path, line_num, result.issues, name_variation_seen, previous_lines)

        for name in all_names:
            if name in line:
                if name not in result.characters:
                    from .storage import dict_to_character
                    result.characters[name] = dict_to_character(existing_data["characters"][name])
                char = result.characters[name]
                appearance = (file_path, line_num)
                if appearance not in char.appearances:
                    char.appearances.append(appearance)
                if current_chapter_title not in char.chapters:
                    char.chapters.append(current_chapter_title)

        for word in all_terms:
            if word in line:
                if word not in result.terms:
                    from .storage import dict_to_term
                    result.terms[word] = dict_to_term(existing_data["terms"][word])
                term = result.terms[word]
                occurrence = (file_path, line_num)
                if occurrence not in term.occurrences:
                    term.occurrences.append(occurrence)

    if current_chapter:
        current_chapter.end_line = len(lines)
        result.chapters.append(current_chapter)

    set_scanned_file(file_path, len(lines))


def scan_path(path: str, output_file: str = None, new_only: bool = False) -> ScanResult:
    files = get_manuscript_files(path)
    if not files:
        print(f"未找到稿件文件: {path}")
        return ScanResult()

    existing_data = load_data()
    baseline_scanned_files = dict(existing_data.get("scanned_files", {}))
    
    existing_data["baseline_scanned_files"] = baseline_scanned_files
    save_data(existing_data)
    
    deleted_files = []
    for scanned_file in baseline_scanned_files:
        if scanned_file not in files:
            deleted_files.append(scanned_file)
    
    if deleted_files:
        from .storage import clear_file_data
        clear_file_data(deleted_files)
        existing_data = load_data()
    
    result = ScanResult()

    print(f"开始扫描 {len(files)} 个文件...")
    if deleted_files:
        print(f"检测到已删除文件 {len(deleted_files)} 个，正在清理旧数据...")
    for file_path in files:
        print(f"  扫描: {os.path.basename(file_path)}")
        scan_file(file_path, result, existing_data, new_only)

    from .commands.time_cmd import detect_contradictions
    time_events = result.time_events
    characters_list = list(result.characters.values())
    time_issues = detect_contradictions(time_events, characters_list, baseline_scanned_files)
    result.issues.extend(time_issues)

    print(f"\n扫描完成:")
    print(f"  发现角色: {len(result.characters)} 个")
    print(f"  发现专有名词: {len(result.terms)} 个")
    print(f"  发现时间事件: {len(result.time_events)} 个")
    print(f"  发现章节: {len(result.chapters)} 个")
    print(f"  发现问题: {len(result.issues)} 个")

    from .storage import save_scan_result
    save_scan_result(result, files, baseline_scanned_files)

    if output_file:
        import json
        output_data = {
            "characters": {k: v.__dict__ for k, v in result.characters.items()},
            "terms": {k: v.__dict__ for k, v in result.terms.items()},
            "time_events": [e.__dict__ for e in result.time_events],
            "chapters": [c.__dict__ for c in result.chapters],
            "issues": [i.__dict__ for i in result.issues],
        }
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        print(f"\n结果已保存到: {output_file}")

    return result
