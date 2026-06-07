import json
with open('.novelcheck/data.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print('=== 章节信息 ===')
for ch in data['chapters']:
    print(f"标题: {ch['title']}")
    print(f"  文件: {ch['file']}")
    print(f"  行范围: {ch['start_line']} - {ch.get('end_line', '无')}")
    print()

print('=== 前5个问题 ===')
for i, issue in enumerate(data['issues'][:5]):
    print(f"{i+1}. 类型: {issue['type']}")
    print(f"   文件: {issue['file']}")
    print(f"   行号: {issue['line']}")
    print()
