import re

test_str = "公元950年3月15日"

pattern3 = r"(\d{4})年(\d{1,2})月(\d{1,2})日"
match3 = re.search(pattern3, test_str)
print("pattern3:", match3.groups() if match3 else "No match")

pattern4 = r"(\d{4})[年](\d{1,2})[月](\d{1,2})[日]"
match4 = re.search(pattern4, test_str)
print("pattern4:", match4.groups() if match4 else "No match")

pattern5 = r"(\d{4})[年\-.](\d{1,2})[月\-.](\d{1,2})[日号]?"
match5 = re.search(pattern5, test_str)
print("pattern5:", match5.groups() if match5 else "No match")

pattern6 = r"(\d{4})年(\d{1,2})月(\d{1,2})"
match6 = re.search(pattern6, test_str)
print("pattern6:", match6.groups() if match6 else "No match")

pattern7 = r"(?:公元)?\s*(\d{4})年(\d{1,2})月(\d{1,2})日"
match7 = re.search(pattern7, test_str)
print("pattern7:", match7.groups() if match7 else "No match")

pattern8 = r"(?:公元)?\s*(\d{4})[年](\d{1,2})[月](\d{1,2})[日]"
match8 = re.search(pattern8, test_str)
print("pattern8:", match8.groups() if match8 else "No match")

print("\nTesting parse_date function:")
from novel_consistency.utils import parse_date
print("parse_date:", parse_date(test_str))
