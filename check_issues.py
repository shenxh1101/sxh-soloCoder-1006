import json
with open('.novelcheck/data.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print('=== 所有问题按文件分布 ===')
issues_by_file = {}
for issue in data['issues']:
    f = issue['file']
    if f not in issues_by_file:
        issues_by_file[f] = []
    issues_by_file[f].append(issue)

for f, issues in issues_by_file.items():
    print(f'{f}: {len(issues)}个问题')
    for i, issue in enumerate(issues[:3]):
        print(f'  {i+1}. 行{issue["line"]}: {issue["type"]} - {issue["message"][:50]}')
    if len(issues) > 3:
        print(f'  ... 还有 {len(issues)-3} 个问题')
    print()
