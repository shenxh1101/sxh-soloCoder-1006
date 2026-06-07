from ..storage import load_data, save_data, dict_to_character, character_to_dict


def run(args):
    data = load_data()

    if args.add_alias:
        name, alias = args.add_alias
        if name not in data["characters"]:
            print(f"角色 '{name}' 不存在，请先扫描稿件或确认角色名")
            return
        char = dict_to_character(data["characters"][name])
        if alias not in char.aliases:
            char.aliases.append(alias)
            data["characters"][name] = character_to_dict(char)
            save_data(data)
            print(f"已为 '{name}' 添加别名: {alias}")
        else:
            print(f"'{name}' 已有别名: {alias}")
        return

    if args.add_relation:
        name, relation, target = args.add_relation
        for n in [name, target]:
            if n not in data["characters"]:
                print(f"角色 '{n}' 不存在，请先扫描稿件或确认角色名")
                return
        char = dict_to_character(data["characters"][name])
        char.relationships[relation] = target
        data["characters"][name] = character_to_dict(char)

        reverse_rel = {
            "父亲": "女儿" if "女" in relation else "儿子",
            "母亲": "女儿" if "女" in relation else "儿子",
            "儿子": "父亲" if "父" in relation else "母亲",
            "女儿": "父亲" if "父" in relation else "母亲",
            "哥哥": "妹妹" if "妹" in relation else "弟弟",
            "弟弟": "哥哥",
            "姐姐": "妹妹" if "妹" in relation else "弟弟",
            "妹妹": "姐姐",
            "师父": "徒弟",
            "徒弟": "师父",
            "丈夫": "妻子",
            "妻子": "丈夫",
        }.get(relation, relation)
        target_char = dict_to_character(data["characters"][target])
        target_char.relationships[reverse_rel] = name
        data["characters"][target] = character_to_dict(target_char)
        save_data(data)
        print(f"已添加关系: {name} → {relation} → {target}")
        return

    if args.set_age:
        name, age_str = args.set_age
        try:
            age = int(age_str)
        except ValueError:
            print(f"年龄必须是数字: {age_str}")
            return
        if name not in data["characters"]:
            print(f"角色 '{name}' 不存在，请先扫描稿件或确认角色名")
            return
        char = dict_to_character(data["characters"][name])
        char.age = age
        data["characters"][name] = character_to_dict(char)
        save_data(data)
        print(f"已设置 '{name}' 年龄: {age}岁")
        return

    if args.name:
        name = args.name
        if name not in data["characters"]:
            print(f"角色 '{name}' 不存在")
            return
        char = dict_to_character(data["characters"][name])
        print(f"\n角色: {char.name}")
        if char.age:
            print(f"  年龄: {char.age}岁")
        if char.aliases:
            print(f"  别名: {', '.join(char.aliases)}")
        if char.first_appearance:
            print(f"  首次出现: {char.first_appearance[0]} 第{char.first_appearance[1]}行")
        if char.relationships:
            print(f"  关系:")
            for rel, target in char.relationships.items():
                print(f"    - {rel}: {target}")
        if char.chapters:
            print(f"  出场章节 ({len(char.chapters)}章):")
            for ch in sorted(char.chapters):
                print(f"    - {ch}")
        if char.appearances:
            print(f"  出场位置 ({len(char.appearances)}处):")
            for file, line in sorted(char.appearances)[:10]:
                print(f"    - {file}:{line}")
            if len(char.appearances) > 10:
                print(f"    ... 还有 {len(char.appearances) - 10} 处")
        return

    chars = [dict_to_character(c) for c in data["characters"].values()]
    if not chars:
        print("暂无角色数据，请先执行 scan 命令扫描稿件")
        return

    print(f"共发现 {len(chars)} 个角色:\n")
    for char in sorted(chars, key=lambda c: c.name):
        info = []
        if char.age:
            info.append(f"{char.age}岁")
        if char.aliases:
            info.append(f"别名: {', '.join(char.aliases)}")
        if char.relationships:
            info.append(f"{len(char.relationships)}个关系")
        info.append(f"{len(char.chapters)}章出场")
        info_str = f"  ({'; '.join(info)})" if info else ""
        print(f"- {char.name}{info_str}")
