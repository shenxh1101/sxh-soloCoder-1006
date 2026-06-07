from ..storage import load_data, save_data, dict_to_term, term_to_dict
from ..utils import find_similar_words


def run(args):
    data = load_data()
    scanned_files = data.get("scanned_files", {})
    baseline_scanned_files = data.get("baseline_scanned_files", {})
    new_only = getattr(args, 'new_only', False)

    def filter_new_occurrences(term_list):
        if not new_only:
            return term_list
        if not baseline_scanned_files or baseline_scanned_files == scanned_files:
            return []
        filtered_terms = []
        for term in term_list:
            new_occurrences = [
                (f, l) for f, l in term.occurrences
                if l > baseline_scanned_files.get(f, 0)
            ]
            if new_occurrences:
                new_term = dict_to_term(term_to_dict(term))
                new_term.occurrences = new_occurrences
                filtered_terms.append(new_term)
        return filtered_terms

    if args.add:
        word, category, description = args.add
        if word in data["terms"]:
            term = dict_to_term(data["terms"][word])
            term.category = category
            term.description = description
            print(f"已更新专有名词: {word}")
        else:
            from ..models import Term
            term = Term(word=word, category=category, description=description)
            print(f"已添加专有名词: {word}")
        data["terms"][word] = term_to_dict(term)
        save_data(data)
        return

    if args.remove:
        word = args.remove
        if word in data["terms"]:
            del data["terms"][word]
            save_data(data)
            print(f"已删除专有名词: {word}")
        else:
            print(f"未找到专有名词: {word}")
        return

    if args.check_typos:
        terms = [dict_to_term(t) for t in data["terms"].values()]
        
        terms = filter_new_occurrences(terms)
        
        if not terms:
            if new_only:
                print("新增内容中未发现专有名词。")
            else:
                print("暂无专有名词数据，请先执行 scan 命令扫描稿件")
            return

        word_list = [t.word for t in terms]
        label = "（新增内容）" if new_only else ""
        print(f"检查疑似错别字{label}...\n")
        found = False

        for term in terms:
            similar = find_similar_words(term.word, word_list, max_distance=1)
            if similar:
                found = True
                print(f"  '{term.word}' 可能的正确写法: {', '.join(similar)}")
                print(f"    分类: {term.category}")
                if term.description:
                    print(f"    描述: {term.description}")
                if term.occurrences:
                    file, line = term.occurrences[0]
                    print(f"    首现位置: {file}:{line}")
                print()

        if not found:
            if new_only:
                print("新增内容中未发现疑似错别字。")
            else:
                print("未发现疑似错别字。")

        all_words = word_list
        for term in terms:
            for file, line in term.occurrences:
                with open(file, "r", encoding="utf-8", errors="ignore") as f:
                    lines = f.readlines()
                    if line - 1 < len(lines):
                        text = lines[line - 1]
                        for w in all_words:
                            if w != term.word and w in text and find_similar_words(term.word, [w], 1):
                                pass
        return

    terms = [dict_to_term(t) for t in data["terms"].values()]
    
    terms = filter_new_occurrences(terms)
    
    if not terms:
        if new_only:
            print("新增内容中未发现专有名词。")
        else:
            print("暂无专有名词数据，请先执行 scan 命令扫描稿件")
        return

    if args.category:
        terms = [t for t in terms if t.category == args.category]
        if not terms:
            print(f"分类 '{args.category}' 下暂无专有名词")
            return

    categories = {}
    for t in terms:
        if t.category not in categories:
            categories[t.category] = []
        categories[t.category].append(t)

    label = "（新增内容）" if new_only else ""
    print(f"共 {len(terms)} 个专有名词{label}，分 {len(categories)} 类:\n")
    for category, items in sorted(categories.items()):
        print(f"【{category}】({len(items)}个)")
        for t in sorted(items, key=lambda x: x.word):
            desc = f" - {t.description}" if t.description else ""
            occ = f" ({len(t.occurrences)}次出现)" if t.occurrences else ""
            print(f"  - {t.word}{desc}{occ}")
        print()
