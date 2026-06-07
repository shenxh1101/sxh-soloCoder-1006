import json
import os
from ..storage import load_data, get_scan_result, dict_to_issue, dict_to_chapter, save_data
from ..models import Severity


def run(args):
    result = get_scan_result()
    data = load_data()
    all_issues = [dict_to_issue(i) for i in data.get("issues", [])]

    if not all_issues:
        print("暂无问题数据，请先执行 scan 命令扫描稿件")
        return

    filtered_issues = all_issues

    if args.new_only:
        new_chapters = [dict_to_chapter(c) for c in data.get("chapters", []) if c.get("is_new")]
        new_chapter_titles = {c.title for c in new_chapters}
        new_chapter_files = {(c.file, c.start_line, c.end_line) for c in new_chapters}

        filtered_issues = []
        for issue in all_issues:
            is_in_new = False
            for file, start, end in new_chapter_files:
                if issue.file == file and start <= issue.line <= (end or 999999):
                    is_in_new = True
                    break
            if is_in_new:
                filtered_issues.append(issue)

        if not filtered_issues:
            print("新增章节中未发现问题。")
            return

    if args.severity != "all":
        filtered_issues = [i for i in filtered_issues if i.severity.value == args.severity]

    if args.type:
        filtered_issues = [i for i in filtered_issues if i.type == args.type]

    if not filtered_issues:
        print("没有符合条件的问题。")
        return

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

    if args.new_only:
        new_chapters = [dict_to_chapter(c) for c in data.get("chapters", []) if c.get("is_new")]
        report_content.append("  检查范围: 新增章节")
        for ch in new_chapters:
            report_content.append(f"    - {ch.title} ({ch.file}:{ch.start_line}-{ch.end_line})")
        report_content.append("")

    report_content.append("=" * 60)
    report_content.append("  问题详情")
    report_content.append("=" * 60)
    report_content.append("")

    severity_order = ["error", "warning", "info"]
    for sev in severity_order:
        if sev not in by_severity:
            continue
        issues = by_severity[sev]
        label = {"error": "[错误]", "warning": "[警告]", "info": "[提示]"}[sev]
        report_content.append(f"【{label}】共 {len(issues)} 个")
        report_content.append("-" * 60)

        for idx, issue in enumerate(issues, 1):
            report_content.append(f"\n{idx}. [{issue.type}] {issue.message}")
            report_content.append(f"   位置: {issue.file}:{issue.line}")
            if issue.context:
                report_content.append(f"   上下文: {issue.context}")
            if issue.suggestion:
                report_content.append(f"   建议: {issue.suggestion}")

        report_content.append("")

    report_content.append("=" * 60)
    report_content.append("  章节概览")
    report_content.append("=" * 60)
    report_content.append("")

    chapters = [dict_to_chapter(c) for c in data.get("chapters", [])]
    for ch in sorted(chapters, key=lambda c: (c.file, c.start_line)):
        issues_in_ch = [
            i for i in filtered_issues
            if i.file == ch.file and ch.start_line <= i.line <= (ch.end_line or 999999)
        ]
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

    report_text = "\n".join(report_content)
    print(report_text)

    if args.output:
        output_data = {
            "summary": {
                "total": len(filtered_issues),
                "by_severity": {k: len(v) for k, v in by_severity.items()},
                "by_type": {k: len(v) for k, v in by_type.items()},
            },
            "issues": [
                {
                    "type": i.type,
                    "message": i.message,
                    "file": i.file,
                    "line": i.line,
                    "severity": i.severity.value,
                    "suggestion": i.suggestion,
                    "context": i.context,
                }
                for i in filtered_issues
            ],
            "chapters": [
                {
                    "title": c.title,
                    "file": c.file,
                    "start_line": c.start_line,
                    "end_line": c.end_line,
                    "is_new": c.is_new,
                }
                for c in [dict_to_chapter(x) for x in data.get("chapters", [])]
            ],
        }

        ext = os.path.splitext(args.output)[1].lower()
        if ext == ".json":
            with open(args.output, "w", encoding="utf-8") as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)
        else:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(report_text)

        print(f"\n报告已保存到: {args.output}")
