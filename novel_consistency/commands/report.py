import json
import os
from collections import defaultdict
from ..storage import load_data, get_scan_result, dict_to_issue, dict_to_chapter, issue_to_dict
from ..models import Severity


def get_issues_by_line(issues):
    grouped = defaultdict(lambda: defaultdict(list))
    for issue in issues:
        grouped[issue.file][issue.line].append(issue)
    return grouped


def filter_issues(all_issues, args, data):
    filtered = all_issues

    if args.new_only:
        filtered = [i for i in filtered if i.is_new]

    if args.severity != "all":
        filtered = [i for i in filtered if i.severity.value == args.severity]

    if args.type:
        filtered = [i for i in filtered if i.type == args.type]

    if args.file:
        filtered = [i for i in filtered if args.file.lower() in i.file.lower()]

    if args.chapter:
        chapters = [dict_to_chapter(c) for c in data.get("chapters", [])]
        matching_chapters = [ch for ch in chapters if args.chapter.lower() in ch.title.lower()]
        matching_files = set(ch.file for ch in matching_chapters)
        matching_ranges = [(ch.file, ch.start_line, ch.end_line or 999999) for ch in matching_chapters]
        
        def in_matching_chapter(issue):
            return any(
                issue.file == f and start <= issue.line <= end
                for f, start, end in matching_ranges
            )
        filtered = [i for i in filtered if in_matching_chapter(i)]

    return filtered


def generate_text_report(filtered_issues, chapters, args, data):
    by_severity = {}
    by_type = {}
    for issue in filtered_issues:
        sev = issue.severity.value
        typ = issue.type
        if sev not in by_severity:
            by_severity[sev] = []
        by_severity[sev].append(issue)
        if typ not in by_type:
            by_type[typ] = []
        by_type[typ].append(issue)

    report_content = []
    report_content.append("=" * 60)
    report_content.append("  小说稿件设定一致性检查报告")
    report_content.append("=" * 60)
    report_content.append("")

    report_content.append("【摘要】")
    report_content.append(f"  总问题数: {len(filtered_issues)}")
    for sev in ["error", "warning", "info"]:
        count = len(by_severity.get(sev, []))
        label = {"error": "错误", "warning": "警告", "info": "提示"}[sev]
        report_content.append(f"  {label}: {count}")
    report_content.append("")

    report_content.append("  按类型分布:")
    for typ, issues in sorted(by_type.items(), key=lambda x: -len(x[1])):
        report_content.append(f"    - {typ}: {len(issues)}个")
    report_content.append("")

    filters_applied = []
    if args.new_only:
        filters_applied.append("新增内容")
    if args.file:
        filters_applied.append(f"文件: {args.file}")
    if args.chapter:
        filters_applied.append(f"章节: {args.chapter}")
    if args.severity != "all":
        filters_applied.append(f"严重程度: {args.severity}")
    if args.type:
        filters_applied.append(f"类型: {args.type}")
    if filters_applied:
        report_content.append("  筛选条件: " + ", ".join(filters_applied))
        report_content.append("")

    if args.new_only:
        scanned_files = data.get("scanned_files", {})
        new_line_info = {}
        for issue in filtered_issues:
            fp = issue.file
            if fp not in new_line_info:
                lines_in_file = [i.line for i in filtered_issues if i.file == fp]
                new_line_info[fp] = (min(lines_in_file), max(lines_in_file))
        report_content.append("  检查范围: 新增内容")
        for fp, (start, end) in sorted(new_line_info.items()):
            report_content.append(f"    - {fp}:{start}-{end}")
        report_content.append("")

    report_content.append("=" * 60)
    report_content.append("  问题详情")
    report_content.append("=" * 60)
    report_content.append("")

    issues_by_file = defaultdict(list)
    for issue in filtered_issues:
        issues_by_file[issue.file].append(issue)

    for file_path in sorted(issues_by_file):
        file_issues = issues_by_file[file_path]
        file_chapters = [ch for ch in chapters if ch.file == file_path]
        file_issues_by_line = defaultdict(list)
        for issue in file_issues:
            file_issues_by_line[issue.line].append(issue)

        report_content.append(f"【{os.path.basename(file_path)}】")
        report_content.append("-" * 60)

        for ch in sorted(file_chapters, key=lambda c: c.start_line):
            ch_issues = []
            for line, issues in file_issues_by_line.items():
                if ch.start_line <= line <= (ch.end_line or 999999):
                    ch_issues.extend(issues)
            if not ch_issues:
                continue

            new_mark = " [新]" if ch.is_new else ""
            report_content.append(f"\n  {ch.title}{new_mark}")
            report_content.append("  " + "-" * 58)

            for line_num in sorted(file_issues_by_line.keys()):
                if not (ch.start_line <= line_num <= (ch.end_line or 999999)):
                    continue
                line_issues = file_issues_by_line[line_num]
                report_content.append(f"\n    第 {line_num} 行:")
                for idx, issue in enumerate(line_issues, 1):
                    sev_label = {"error": "[错误]", "warning": "[警告]", "info": "[提示]"}[issue.severity.value]
                    report_content.append(f"      {idx}. {sev_label} [{issue.type}] {issue.message}")
                    if issue.context:
                        report_content.append(f"         上下文: {issue.context}")
                    if issue.suggestion:
                        report_content.append(f"         建议: {issue.suggestion}")

        report_content.append("")

    report_content.append("=" * 60)
    report_content.append("  章节概览")
    report_content.append("=" * 60)
    report_content.append("")

    files_with_issues = set(i.file for i in filtered_issues)
    filtered_chapters = [ch for ch in chapters if ch.file in files_with_issues]

    for ch in sorted(filtered_chapters, key=lambda c: (c.file, c.start_line)):
        issues_in_ch = [
            i for i in filtered_issues
            if i.file == ch.file and ch.start_line <= i.line <= (ch.end_line or 999999)
        ]
        if not issues_in_ch and not (args.new_only and ch.is_new):
            continue
        new_mark = " [新]" if ch.is_new else ""
        report_content.append(f"  {ch.title}{new_mark}")
        report_content.append(f"    位置: {ch.file}:{ch.start_line}-{ch.end_line}")
        if issues_in_ch:
            sev_counts = {}
            for i in issues_in_ch:
                s = i.severity.value
                sev_counts[s] = sev_counts.get(s, 0) + 1
            sev_str = ", ".join(
                f"{label}:{count}"
                for s, label in [("error", "错误"), ("warning", "警告"), ("info", "提示")]
                for count in [sev_counts.get(s, 0)] if count > 0
            )
            report_content.append(f"    问题: {len(issues_in_ch)}个 ({sev_str})")
        else:
            report_content.append(f"    问题: 无")
        report_content.append("")

    return "\n".join(report_content)


def generate_json_report(filtered_issues, chapters, args, data):
    output = {
        "summary": {
            "total": len(filtered_issues),
            "by_severity": defaultdict(int),
            "by_type": defaultdict(int),
        },
        "filters": {},
        "files": {},
    }

    for issue in filtered_issues:
        output["summary"]["by_severity"][issue.severity.value] += 1
        output["summary"]["by_type"][issue.type] += 1

    output["summary"]["by_severity"] = dict(output["summary"]["by_severity"])
    output["summary"]["by_type"] = dict(output["summary"]["by_type"])

    if args.new_only:
        output["filters"]["new_only"] = True
    if args.file:
        output["filters"]["file"] = args.file
    if args.chapter:
        output["filters"]["chapter"] = args.chapter
    if args.severity != "all":
        output["filters"]["severity"] = args.severity
    if args.type:
        output["filters"]["type"] = args.type

    issues_by_file = defaultdict(lambda: {"lines": defaultdict(list)})

    for issue in filtered_issues:
        issue_dict = {
            "type": issue.type,
            "message": issue.message,
            "severity": issue.severity.value,
            "context": issue.context,
            "suggestion": issue.suggestion,
        }
        issues_by_file[issue.file]["lines"][issue.line].append(issue_dict)

    for file_path, file_data in issues_by_file.items():
        output["files"][file_path] = {
            "chapters": [],
        }

        file_chapters = [ch for ch in chapters if ch.file == file_path]
        for ch in sorted(file_chapters, key=lambda c: c.start_line):
            ch_lines = {}
            for line_num, issues in file_data["lines"].items():
                if ch.start_line <= line_num <= (ch.end_line or 999999):
                    ch_lines[str(line_num)] = issues
            if ch_lines:
                output["files"][file_path]["chapters"].append({
                    "title": ch.title,
                    "is_new": ch.is_new,
                    "start_line": ch.start_line,
                    "end_line": ch.end_line,
                    "lines": ch_lines,
                })

    return json.dumps(output, ensure_ascii=False, indent=2)


def generate_markdown_report(filtered_issues, chapters, args, data):
    by_severity = {}
    by_type = {}
    for issue in filtered_issues:
        sev = issue.severity.value
        typ = issue.type
        if sev not in by_severity:
            by_severity[sev] = []
        by_severity[sev].append(issue)
        if typ not in by_type:
            by_type[typ] = []
        by_type[typ].append(issue)

    md = []
    md.append("# 小说稿件设定一致性检查报告")
    md.append("")
    md.append("## 摘要")
    md.append("")
    md.append(f"- **总问题数**: {len(filtered_issues)}")
    for sev in ["error", "warning", "info"]:
        count = len(by_severity.get(sev, []))
        label = {"error": "错误", "warning": "警告", "info": "提示"}[sev]
        md.append(f"- **{label}**: {count}")
    md.append("")

    md.append("### 按类型分布")
    md.append("")
    for typ, issues in sorted(by_type.items(), key=lambda x: -len(x[1])):
        md.append(f"- {typ}: {len(issues)} 个")
    md.append("")

    filters_applied = []
    if args.new_only:
        filters_applied.append("新增内容")
    if args.file:
        filters_applied.append(f"文件: `{args.file}`")
    if args.chapter:
        filters_applied.append(f"章节: `{args.chapter}`")
    if args.severity != "all":
        filters_applied.append(f"严重程度: `{args.severity}`")
    if args.type:
        filters_applied.append(f"类型: `{args.type}`")
    if filters_applied:
        md.append("### 筛选条件")
        md.append("")
        for f in filters_applied:
            md.append(f"- {f}")
        md.append("")

    md.append("## 问题详情")
    md.append("")

    issues_by_file = defaultdict(list)
    for issue in filtered_issues:
        issues_by_file[issue.file].append(issue)

    for file_path in sorted(issues_by_file.keys()):
        file_issues = issues_by_file[file_path]
        file_chapters = [ch for ch in chapters if ch.file == file_path]
        file_issues_by_line = defaultdict(list)
        for issue in file_issues:
            file_issues_by_line[issue.line].append(issue)

        md.append(f"### {os.path.basename(file_path)}")
        md.append("")

        for ch in sorted(file_chapters, key=lambda c: c.start_line):
            ch_issues = []
            for line, issues in file_issues_by_line.items():
                if ch.start_line <= line <= (ch.end_line or 999999):
                    ch_issues.extend(issues)
            if not ch_issues:
                continue

            new_mark = " [新]" if ch.is_new else ""
            md.append(f"#### {ch.title}{new_mark}")
            md.append("")

            for line_num in sorted(file_issues_by_line.keys()):
                if not (ch.start_line <= line_num <= (ch.end_line or 999999)):
                    continue
                line_issues = file_issues_by_line[line_num]
                md.append(f"**第 {line_num} 行**")
                md.append("")
                for idx, issue in enumerate(line_issues, 1):
                    sev_label = {"error": "[错误]", "warning": "[警告]", "info": "[提示]"}[issue.severity.value]
                    md.append(f"{idx}. **{sev_label}** - [{issue.type}] {issue.message}")
                    md.append("")
                    if issue.context:
                        md.append(f"   ```")
                        md.append(f"   {issue.context}")
                        md.append(f"   ```")
                        md.append("")
                    if issue.suggestion:
                        md.append(f"   **[建议]**: {issue.suggestion}")
                        md.append("")

    md.append("## 章节概览")
    md.append("")

    files_with_issues = set(i.file for i in filtered_issues)
    filtered_chapters = [ch for ch in chapters if ch.file in files_with_issues]

    for ch in sorted(filtered_chapters, key=lambda c: (c.file, c.start_line)):
        issues_in_ch = [
            i for i in filtered_issues
            if i.file == ch.file and ch.start_line <= i.line <= (ch.end_line or 999999)
        ]
        if not issues_in_ch and not (args.new_only and ch.is_new):
            continue
        new_mark = " [新]" if ch.is_new else ""
        md.append(f"### {ch.title}{new_mark}")
        md.append("")
        md.append(f"- **位置**: `{ch.file}:{ch.start_line}-{ch.end_line}`")
        if issues_in_ch:
            sev_counts = {}
            for i in issues_in_ch:
                s = i.severity.value
                sev_counts[s] = sev_counts.get(s, 0) + 1
            sev_str = ", ".join(
                f"{label}: {count}"
                for s, label in [("error", "错误"), ("warning", "警告"), ("info", "提示")]
                for count in [sev_counts.get(s, 0)] if count > 0
            )
            md.append(f"- **问题**: {len(issues_in_ch)} 个 ({sev_str})")
        else:
            md.append("- **问题**: 无")
        md.append("")

    return "\n".join(md)


def run(args):
    result = get_scan_result()
    data = load_data()

    all_issues = [dict_to_issue(i) for i in data.get("issues", [])]
    all_chapters = [dict_to_chapter(c) for c in data.get("chapters", [])]

    if not all_issues:
        print("暂无问题数据，请先执行 scan 命令扫描稿件")
        return

    filtered_issues = filter_issues(all_issues, args, data)

    if not filtered_issues:
        print("没有符合条件的问题。")
        return

    if args.format == "text":
        report = generate_text_report(filtered_issues, all_chapters, args, data)
        print(report)
    elif args.format == "json":
        report = generate_json_report(filtered_issues, all_chapters, args, data)
        print(report)
    elif args.format == "markdown":
        report = generate_markdown_report(filtered_issues, all_chapters, args, data)
        print(report)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"\n报告已保存到: {args.output}")
