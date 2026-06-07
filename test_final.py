import os
import sys
import shutil
sys.path.insert(0, 'd:\\code\\TraeProjects\\1006')

from novel_consistency.scanner import scan_path
from novel_consistency.storage import load_data

print("=" * 60)
print("测试完整流程 - 基线保存和增量检查")
print("=" * 60)

# 1. 清除旧数据
print("\n1. 清除旧数据...")
if os.path.exists('.novelcheck'):
    shutil.rmtree('.novelcheck')
    print("   已清除 .novelcheck 目录")

# 2. 第一次扫描（建立基线）
print("\n2. 第一次扫描（建立基线）...")
result1 = scan_path('test_manuscript')
print(f"   扫描完成，发现 {len(result1.issues)} 个问题")

# 检查数据
data1 = load_data()
print(f"   baseline_scanned_files: {data1.get('baseline_scanned_files', {})}")
print(f"   scanned_files: {data1.get('scanned_files', {})}")

# 3. 测试 time --new-only（应该显示0个）
print("\n3. 测试 time --new-only（基线后）...")
os.system('python novelcheck.py time --list --new-only')

# 4. 测试 term --new-only（应该显示0个）
print("\n4. 测试 term --new-only（基线后）...")
os.system('python novelcheck.py term --new-only')

# 5. 添加新内容到第三章
print("\n5. 添加新内容到第三章...")
with open('test_manuscript\\第三章 退隐江湖.txt', 'a', encoding='utf-8') as f:
    f.write("\n公元1000年正月，正值秋季。\n")
    f.write("李云飞今年75岁，他在桃花村安详地度过了晚年。\n")
    f.write("苏雨桐今年60岁，她陪伴在他身边。\n")
    f.write("慕容雪今年65岁，她也在桃花村定居了。\n")
print("   已添加4行新内容（第86-89行）")

# 检查第三章行数
with open('test_manuscript\\第三章 退隐江湖.txt', 'r', encoding='utf-8') as f:
    lines = f.readlines()
print(f"   第三章现在有 {len(lines)} 行")

# 6. 第二次扫描
print("\n6. 第二次扫描（添加新内容后）...")
result2 = scan_path('test_manuscript')
print(f"   扫描完成，发现 {len(result2.issues)} 个问题")

# 检查数据
data2 = load_data()
print(f"   baseline_scanned_files: {data2.get('baseline_scanned_files', {})}")
print(f"   scanned_files: {data2.get('scanned_files', {})}")

# 7. 测试 time --new-only（应该显示新增内容）
print("\n7. 测试 time --new-only（添加新内容后）...")
os.system('python novelcheck.py time --list --new-only')

# 8. 测试 time --check-contradictions --new-only
print("\n8. 测试 time --check-contradictions --new-only...")
os.system('python novelcheck.py time --check-contradictions --new-only')

# 9. 测试 term --new-only
print("\n9. 测试 term --new-only（添加新内容后）...")
os.system('python novelcheck.py term --new-only')

# 10. 测试 report --new-only
print("\n10. 测试 report --new-only...")
os.system('python novelcheck.py report --new-only')

print("\n" + "=" * 60)
print("测试完成")
print("=" * 60)
