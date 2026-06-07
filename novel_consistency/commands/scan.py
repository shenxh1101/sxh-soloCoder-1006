from ..scanner import scan_path


def run(args):
    scan_path(args.path, args.output)
