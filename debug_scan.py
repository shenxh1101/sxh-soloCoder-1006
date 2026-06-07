import json
import sys
sys.path.insert(0, 'd:\\code\\TraeProjects\\1006')

from novel_consistency.scanner import scan_path
from novel_consistency.storage import issue_to_dict

result = scan_path('test_manuscript')

print(f"\n=== 扫描结果中的问题数: {len(result.issues)} ===")

issues_by_file = {}
for issue in result.issues:
    f = issue.file
    if f not in issues_by_file:
        issues_by_file[f] = []
    issues_by_file[f].append(issue)

for f, issues in issues_by_file.items():
    print(f'\n{f}: {len(issues)}个问题')
    print(f'  前3个问题:')
    for i, issue in enumerate(issues[:3]):
        print(f'    {i+1}. 行{issue.line}: {issue.type} - is_new={issue.is_new}')

print(f"\n=== 转换为字典后的问题数: {len([issue_to_dict(i) for i in result.issues])} ===")
