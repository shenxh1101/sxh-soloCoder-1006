import argparse
import sys
from . import __version__
from .commands import scan, role, term, time_cmd, report


def main():
    parser = argparse.ArgumentParser(
        prog="novelcheck",
        description="小说稿件设定一致性检查工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  novelcheck scan ./manuscripts            # 扫描稿件目录
  novelcheck scan chap1.txt                # 扫描单个文件
  novelcheck role                          # 列出所有角色
  novelcheck role --name 张三              # 查看特定角色详情
  novelcheck term --list                   # 列出专有名词
  novelcheck term --add 玄铁剑 道具 由玄铁铸就的神剑
  novelcheck time                          # 生成时间线
  novelcheck report                        # 输出问题报告
  novelcheck report --new-only             # 只检查新增章节
        """,
    )

    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    scan_parser = subparsers.add_parser("scan", help="扫描稿件")
    scan_parser.add_argument("path", help="稿件目录或文件路径")
    scan_parser.add_argument("--config", default=None, help="配置文件路径")
    scan_parser.add_argument("--output", "-o", default=None, help="扫描结果输出文件")

    role_parser = subparsers.add_parser("role", help="角色管理")
    role_parser.add_argument("--name", help="指定角色名称查看详情")
    role_parser.add_argument("--add-alias", nargs=2, metavar=("NAME", "ALIAS"), help="为角色添加别名")
    role_parser.add_argument("--add-relation", nargs=3, metavar=("NAME", "RELATION", "TARGET"), help="添加角色关系")
    role_parser.add_argument("--set-age", nargs=2, metavar=("NAME", "AGE"), help="设置角色年龄")

    term_parser = subparsers.add_parser("term", help="专有名词管理")
    term_parser.add_argument("--list", action="store_true", help="列出所有专有名词")
    term_parser.add_argument("--add", nargs=3, metavar=("WORD", "CATEGORY", "DESCRIPTION"), help="添加专有名词")
    term_parser.add_argument("--remove", metavar="WORD", help="删除专有名词")
    term_parser.add_argument("--category", help="按分类筛选")
    term_parser.add_argument("--check-typos", action="store_true", help="检查疑似错别字")
    term_parser.add_argument("--new-only", action="store_true", help="只检查新增内容")

    time_parser = subparsers.add_parser("time", help="时间线管理")
    time_parser.add_argument("--list", action="store_true", help="列出时间线")
    time_parser.add_argument("--check-contradictions", action="store_true", help="检查时间矛盾")
    time_parser.add_argument("--new-only", action="store_true", help="只检查新增内容")

    report_parser = subparsers.add_parser("report", help="生成报告")
    report_parser.add_argument("--output", "-o", help="报告输出文件")
    report_parser.add_argument("--new-only", action="store_true", help="只检查新增内容")
    report_parser.add_argument("--severity", choices=["error", "warning", "info", "all"], default="all", help="按严重程度筛选")
    report_parser.add_argument("--type", help="按问题类型筛选")
    report_parser.add_argument("--file", help="按文件筛选（支持部分文件名匹配）")
    report_parser.add_argument("--chapter", help="按章节标题筛选（支持部分标题匹配）")
    report_parser.add_argument("--format", choices=["text", "json", "markdown"], default="text", help="输出格式")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "scan":
        scan.run(args)
    elif args.command == "role":
        role.run(args)
    elif args.command == "term":
        term.run(args)
    elif args.command == "time":
        time_cmd.run(args)
    elif args.command == "report":
        report.run(args)


if __name__ == "__main__":
    main()
