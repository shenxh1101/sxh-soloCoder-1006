import re

s = "公元950年3月15日"
print("len('950'):", len("950"))

pattern3 = r"(\d{3})年(\d{1,2})月"
match3 = re.search(pattern3, s)
print("pattern3 (3 digits):", match3.groups() if match3 else "No match")

pattern4 = r"(\d{3,4})年(\d{1,2})月"
match4 = re.search(pattern4, s)
print("pattern4 (3-4 digits):", match4.groups() if match4 else "No match")

# Also test with leading zero
s2 = "公元0950年3月15日"
print("\nWith leading zero:", s2)
match5 = re.search(r"(\d{4})年(\d{1,2})月", s2)
print("match5 (4 digits):", match5.groups() if match5 else "No match")
