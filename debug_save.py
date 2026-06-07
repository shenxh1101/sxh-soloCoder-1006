import json
import sys
sys.path.insert(0, 'd:\\code\\TraeProjects\\1006')

from novel_consistency.scanner import scan_path
from novel_consistency.storage import load_data, save_data, save_scan_result, issue_to_dict, dict_to_issue
from novel_consistency.models import ScanResult

# 先清除旧数据
import os
import shutil
if os.path.exists('.novelcheck'):
    shutil.rmtree('.novelcheck')

# 扫描
result = scan_path('test_manuscript')
print(f"\n扫描完成，result.issues 数量: {len(result.issues)}")

# 检查 result.issues 中的文件分布
issues_by_file = {}
for issue in result.issues:
    f = issue.file
    if f not in issues_by_file:
        issues_by_file[f] = 0
    issues_by_file[f] += 1
print(f"result.issues 文件分布: {issues_by_file}")

# 手动模拟 save_scan_result 的问题处理部分
files = ['test_manuscript\\第一章 初入江湖.txt', 'test_manuscript\\第三章 退隐江湖.txt', 'test_manuscript\\第二章 名震江湖.txt']
scanned_file_set = set(files)
print(f"\nscanned_file_set: {scanned_file_set}")

# 检查 result.issues 中的问题是否都在 scanned_file_set 中
for issue in result.issues:
    if issue.file not in scanned_file_set:
        print(f"警告: issue.file '{issue.file}' 不在 scanned_file_set 中")

# 测试转换
print(f"\n转换前: {len(result.issues)} 个问题")
converted = [issue_to_dict(i) for i in result.issues]
print(f"转换后: {len(converted)} 个问题")

# 测试保存
print(f"\n开始保存...")
save_scan_result(result, files, {})

# 检查保存后的数据
data = load_data()
print(f"保存后 data['issues'] 数量: {len(data['issues'])}")

# 检查保存后的问题
saved_issues_by_file = {}
for issue in data['issues']:
    f = issue['file']
    if f not in saved_issues_by_file:
        saved_issues_by_file[f] = 0
    saved_issues_by_file[f] += 1
print(f"保存后 issues 文件分布: {saved_issues_by_file}")
