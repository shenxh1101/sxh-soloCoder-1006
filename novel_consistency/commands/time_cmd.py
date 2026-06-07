from ..storage import load_data, save_data, dict_to_time_event, time_event_to_dict, dict_to_character
from ..models import Issue, Severity


FLASHBACK_MARKERS = ["回忆", "倒叙", "多年前", "很久以前", "记得", "想起", "当年", "那时候", "从前", "过去", "以前", "忆", "回想", "记忆中"]


def is_flashback(text: str) -> bool:
    return any(marker in text for marker in FLASHBACK_MARKERS)


def detect_contradictions(events, characters, scanned_files: dict = None):
    if scanned_files is None:
        scanned_files = {}

    issues = []

    date_events = [e for e in events if e.year is not None]
    date_events.sort(key=lambda e: (e.year or 9999, e.month or 99, e.day or 99, e.line))

    for i in range(len(date_events)):
        for j in range(i + 1, len(date_events)):
            e1, e2 = date_events[i], date_events[j]

            if e1.year > e2.year:
                issues.append(Issue(
                    type="时间顺序矛盾",
                    message=f"时间线顺序错误: '{e1.date_str}'({e1.year}年) 在 '{e2.date_str}'({e2.year}年) 之后",
                    file=e2.file,
                    line=e2.line,
                    severity=Severity.ERROR,
                    suggestion=f"请核对两个事件的时间顺序，{e1.date_str} 应该在 {e2.date_str} 之前",
                    context=f"{e1.event[:30]}... vs {e2.event[:30]}...",
                    is_new=e2.line > scanned_files.get(e2.file, 0),
                ))
                continue

            if e1.year == e2.year:
                if e1.month and e2.month and e1.month > e2.month:
                    issues.append(Issue(
                        type="时间顺序矛盾",
                        message=f"时间线顺序错误: '{e1.date_str}' 在 '{e2.date_str}' 之后",
                        file=e2.file,
                        line=e2.line,
                        severity=Severity.ERROR,
                        suggestion=f"请核对两个事件的时间顺序",
                        context=f"{e1.event[:30]}... vs {e2.event[:30]}...",
                        is_new=e2.line > scanned_files.get(e2.file, 0),
                    ))
                    continue

                if e1.month and e2.month and e1.season and e2.season:
                    season_order = {"春季": 1, "夏季": 2, "秋季": 3, "冬季": 4}
                    if season_order.get(e1.season, 0) > season_order.get(e2.season, 0) and e1.month < e2.month:
                        issues.append(Issue(
                            type="季节矛盾",
                            message=f"季节顺序矛盾: {e1.date_str}({e1.season}) vs {e2.date_str}({e2.season})",
                            file=e2.file,
                            line=e2.line,
                            severity=Severity.WARNING,
                            suggestion=f"请核对季节描述顺序是否正确",
                            context=f"{e1.event[:30]}... vs {e2.event[:30]}...",
                            is_new=e2.line > scanned_files.get(e2.file, 0),
                        ))

    order_events = sorted(events, key=lambda e: (e.file, e.line))
    last_event = None
    for event in order_events:
        if event.year is None or last_event is None or last_event.year is None:
            if event.year is not None:
                last_event = event
            continue

        if is_flashback(event.event):
            last_event = event
            continue

        curr_date = (event.year, event.month or 0, event.day or 0)
        last_date = (last_event.year, last_event.month or 0, last_event.day or 0)

        if curr_date < last_date:
            date_str_curr = f"{event.year}年"
            if event.month:
                date_str_curr += f"{event.month}月"
            if event.day:
                date_str_curr += f"{event.day}日"

            date_str_last = f"{last_event.year}年"
            if last_event.month:
                date_str_last += f"{last_event.month}月"
            if last_event.day:
                date_str_last += f"{last_event.day}日"

            issues.append(Issue(
                type="时间顺序矛盾",
                message=f"时间倒退: 前文为 {date_str_last}，此处又回到 {date_str_curr}",
                file=event.file,
                line=event.line,
                severity=Severity.ERROR,
                suggestion="请确认此处是否为倒叙。如果是倒叙，建议添加 '回忆'、'多年前' 等倒叙标记；如果不是倒叙，请修正时间顺序。",
                context=f"前文: {last_event.event[:30]}... vs 此处: {event.event[:30]}...",
                is_new=event.line > scanned_files.get(event.file, 0),
            ))

        last_event = event

    char_ages = {}
    for event in events:
        if event.age_mention:
            name, age = event.age_mention
            if name not in char_ages:
                char_ages[name] = []
            char_ages[name].append((event, age))

    seen_age = set()
    for name, age_list in char_ages.items():
        for i in range(len(age_list)):
            for j in range(i + 1, len(age_list)):
                e1, age1 = age_list[i]
                e2, age2 = age_list[j]

                if e1.year and e2.year:
                    key = (name, e1.year, e2.year)
                    if key in seen_age:
                        continue
                    seen_age.add(key)
                    year_diff = e2.year - e1.year
                    expected_age = age1 + year_diff
                    if expected_age != age2:
                        issues.append(Issue(
                            type="年龄矛盾",
                            message=f"角色 '{name}' 年龄矛盾: {e1.year}年{age1}岁，{e2.year}年应为{expected_age}岁，实际{age2}岁",
                            file=e2.file,
                            line=e2.line,
                            severity=Severity.ERROR,
                            suggestion=f"请核对 '{name}' 在不同时间点的年龄是否正确，时间跨度{year_diff}年年龄应增长{year_diff}岁",
                            context=f"{e1.event[:30]}... vs {e2.event[:30]}...",
                            is_new=e2.line > scanned_files.get(e2.file, 0),
                        ))
                elif e1.year == e2.year or (e1.year is None and e2.year is None):
                    key = (name, e1.year, e2.year, age1, age2)
                    if key in seen_age:
                        continue
                    seen_age.add(key)
                    if age1 != age2:
                        issues.append(Issue(
                            type="年龄矛盾",
                            message=f"角色 '{name}' 同一年龄矛盾: 一处{age1}岁，另一处{age2}岁",
                            file=e2.file,
                            line=e2.line,
                            severity=Severity.ERROR,
                            suggestion=f"请核对 '{name}' 的年龄，同一时间年龄应该一致",
                            context=f"{e1.event[:30]}... vs {e2.event[:30]}...",
                            is_new=e2.line > scanned_files.get(e2.file, 0),
                        ))

    seen_season = set()
    for event in events:
        if event.month and event.season:
            expected_season = get_expected_season(event.month)
            if expected_season and event.season != expected_season:
                key = (event.year, event.month, event.season)
                if key in seen_season:
                    continue
                seen_season.add(key)
                issues.append(Issue(
                    type="季节矛盾",
                    message=f"{event.date_str} 的月份 {event.month}月 与季节 {event.season} 不符，应为 {expected_season}",
                    file=event.file,
                    line=event.line,
                    severity=Severity.ERROR,
                    suggestion=f"请核对季节描述是否正确，{event.month}月属于{expected_season}",
                    context=event.event[:50],
                    is_new=event.line > scanned_files.get(event.file, 0),
                ))

    seen_issues = set()
    unique_issues = []
    for issue in issues:
        key = (issue.type, issue.file, issue.line, issue.message)
        if key not in seen_issues:
            seen_issues.add(key)
            unique_issues.append(issue)

    return unique_issues


def get_expected_season(month):
    if month in [3, 4, 5]:
        return "春季"
    if month in [6, 7, 8]:
        return "夏季"
    if month in [9, 10, 11]:
        return "秋季"
    if month in [12, 1, 2]:
        return "冬季"
    return None


def run(args):
    data = load_data()
    events = [dict_to_time_event(e) for e in data["time_events"]]
    characters = [dict_to_character(c) for c in data["characters"].values()]
    scanned_files = data.get("scanned_files", {})
    baseline_scanned_files = data.get("baseline_scanned_files", {})

    if not events:
        print("暂无时间事件数据，请先执行 scan 命令扫描稿件")
        return

    if getattr(args, 'new_only', False):
        if not baseline_scanned_files or baseline_scanned_files == scanned_files:
            events = []
        else:
            events = [e for e in events if e.line > baseline_scanned_files.get(e.file, 0)]

    if args.check_contradictions:
        issues = detect_contradictions(events, characters, baseline_scanned_files)
        
        if getattr(args, 'new_only', False):
            issues = [i for i in issues if i.is_new]
        
        data["issues"] = [i for i in data["issues"] if i.get("type") not in ["年龄矛盾", "季节矛盾", "时间顺序矛盾"]]
        data["issues"].extend([i.__dict__ for i in issues])
        save_data(data)

        if issues:
            print(f"发现 {len(issues)} 个时间相关矛盾:\n")
            for i, issue in enumerate(issues, 1):
                severity_icon = {"error": "[错误]", "warning": "[警告]", "info": "[提示]"}.get(issue.severity.value, "")
                print(f"{i}. {severity_icon} [{issue.type}] {issue.message}")
                print(f"   位置: {issue.file}:{issue.line}")
                if issue.suggestion:
                    print(f"   建议: {issue.suggestion}")
                print()
        else:
            if getattr(args, 'new_only', False):
                print("新增内容中未发现时间线矛盾。")
            else:
                print("未发现时间线矛盾。")
        return

    sorted_events = sorted(
        events,
        key=lambda e: (
            e.year or 9999,
            e.month or 99,
            e.day or 99,
            e.line,
        ),
    )

    label = "（新增内容）" if getattr(args, 'new_only', False) else ""
    print(f"时间线{label}（共 {len(sorted_events)} 个事件）:\n")

    current_year = None
    for event in sorted_events:
        year_display = f"{event.year}年" if event.year else "???"
        month_display = f"{event.month}月" if event.month else ""
        day_display = f"{event.day}日" if event.day else ""
        season_display = f"[{event.season}]" if event.season else ""

        date_parts = [p for p in [year_display, month_display, day_display] if p]
        date_str = " ".join(date_parts)

        if event.year != current_year:
            if current_year is not None:
                print()
            current_year = event.year
            print(f"══════════ {year_display} ══════════")
            print()

        age_str = ""
        if event.age_mention:
            name, age = event.age_mention
            age_str = f" <{name} {age}岁>"

        print(f"  {date_str} {season_display}{age_str}")
        print(f"    事件: {event.event[:80]}")
        if len(event.event) > 80:
            print(f"          {event.event[80:160]}")
        print(f"    位置: {event.file}:{event.line}")
        print()
