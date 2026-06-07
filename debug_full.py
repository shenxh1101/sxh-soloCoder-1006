import json
import os
import shutil
import sys
sys.path.insert(0, 'd:\\code\\TraeProjects\\1006')

from novel_consistency.scanner import scan_path
from novel_consistency.storage import load_data, save_data

# 第一步：清除旧数据并建立基线
print("=" * 60)
print("第一步：清除旧数据并建立基线")
print("=" * 60)
if os.path.exists('.novelcheck'):
    shutil.rmtree('.novelcheck')

result = scan_path('test_manuscript')
print(f"\n基线扫描完成，result.issues 数量: {len(result.issues)}")

data = load_data()
print(f"保存后 data['issues'] 数量: {len(data['issues'])}")

# 第二步：添加新内容
print("\n" + "=" * 60)
print("第二步：添加新内容到第三章")
print("=" * 60)

# 读取第三章
with open('test_manuscript\\第三章 退隐江湖.txt', 'r', encoding='utf-8') as f:
    content = f.read()

# 确保没有多余的末尾空行
if not content.endswith('\n\n'):
    new_content = content.rstrip() + '\n\n公元990年10月，正值春季。\n李云飞今年65岁，他终于击败了幽冥教教主。\n苏雨桐今年50岁，她在桃花村等待丈夫归来。\n慕容雪今年55岁，她也回到了自己的门派。\n'
    with open('test_manuscript\\第三章 退隐江湖.txt', 'w', encoding='utf-8') as f:
        f.write(new_content)
    print("已添加新内容")
else:
    print("第三章已经有新内容了")

# 第三步：重新扫描
print("\n" + "=" * 60)
print("第三步：重新扫描")
print("=" * 60)

# 先检查扫描前的数据
data_before = load_data()
print(f"\n扫描前 data['issues'] 数量: {len(data_before['issues'])}")
print(f"扫描前 baseline_scanned_files: {data_before.get('baseline_scanned_files', {})}")
print(f"扫描前 scanned_files: {data_before.get('scanned_files', {})}")

result2 = scan_path('test_manuscript')
print(f"\n重新扫描完成，result2.issues 数量: {len(result2.issues)}")

data_after = load_data()
print(f"保存后 data['issues'] 数量: {len(data_after['issues'])}")

# 检查问题分布
issues_by_file = {}
for issue in data_after['issues']:
    f = issue['file']
    if f not in issues_by_file:
        issues_by_file[f] = []
    issues_by_file[f].append(issue)

print("\n保存后问题分布:")
for f, issues in issues_by_file.items():
    print(f"  {f}: {len(issues)}个问题")
    for i, issue in enumerate(issues[:3]):
        print(f"    {i+1}. 行{issue['line']}: {issue['type']} - is_new={issue.get('is_new', False)}")
