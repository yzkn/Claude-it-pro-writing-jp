#!/usr/bin/env python3
"""推敲の前後で、意味に関わる語が増減した箇所を一覧にする。

使い方:
  python jp_diff.py 対象.md              Git の HEAD にある版と比べる
  python jp_diff.py 原文.md 修正後.md    2 つのファイルを比べる

数値、英字の語、否定、可能、推量、義務、許可、条件、範囲などを数える。
出力は確認する候補で、誤りとは限らない。語の増減に表れない意味の変化は検出できない。
終了コードは、比較できれば 0、比較できなければ 2。
"""
import argparse
import difflib
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from pathlib import Path

# (表示名, 正規表現)。同じ位置では上にあるものを優先する。
MARKERS = [
    ("義務", r"なけ(?:れば|りゃ)(?:なりません|ならない|いけない|いけません)|なくては(?:ならない|なりません|いけない|いけません)|必要が(?:ある|あり)|べき(?!等)|必須|(?:する|行う|とする|できる)こと(?=[。\n]|$)"),
    ("禁止", r"しないこと(?=[。\n]|$)|ては(?:ならない|なりません|いけない|いけません)|禁止|ないでください"),
    ("推奨", r"ことが望ましい|望ましい|推奨|(?:勧|すす)め(?=し|る|で|ま)"),
    ("許可", r"て(?:も)?(?:よい|良い|いい|かまわない|構わない|かまいません|構いません)|任意"),
    ("推量", r"場合が(?:ある|あり)|ことが(?:ある|あり)(?!ません)|可能性|かもしれ(?:ない|ません)|おそれ|恐れ|だろう|でしょう|と(?:思われ|考えられ|見られ|推測)|はず(?=[だで。])|おそらく|恐らく|(?<=[たるい])(?:よう|らしい)(?=[だで。])"),
    ("予定", r"予定|見込み|計画"),
    ("不明 (未定、調査中)", r"不明|未定|未確認|調査中|検討中"),
    ("伝聞", r"とのこと|によると|によれば|(?<=[るたいだ])そう(?:だ|です)"),
    ("不可能", r"(?:でき|出来)(?:ない|ません|なかった|ず)|不可能?"),
    ("可能", r"(?:でき|出来)(?:る|ます|た|ました|れば|て)|可能"),
    ("否定", r"ません|(?<!少)な(?:い|かった|く(?=[、てな]))|(?<=[さらかがたばまわせれえけめべ])ず(?=[、に])"),
    ("限定 (だけ、のみ)", r"だけ|のみ|に限(?:り|る|って)"),
    ("例外 (除く、以外)", r"を除[くいき]|以外|ただし|但し"),
    ("条件 (場合、とき)", r"場合|とき(?=[はにも、の])|時(?=[はにも、])|際(?=[はにも、])|(?<=[るたい])なら(?:ば)?"),
    ("以上", r"以上"), ("以下", r"以下"), ("未満", r"未満"), ("以内", r"以内"),
    ("超える", r"を?(?:超え|こえ|超過|上回)"), ("以前", r"以前"), ("以後", r"以後|以降"),
    ("概数 (約、程度)", r"約(?=\s*\d)|およそ|おおよそ|程度|ほぼ|前後"),
    ("全体 (すべて、常に)", r"すべて|全て|(?<![正通非])常に|必ず"),
    ("一部 (主に、多く)", r"一部|主に|多くの|ほとんど|大半"),
    ("上限・下限", r"最大|最小|最低|最長|最短|上限|下限"),
    ("頻度", r"毎(?:回|日|週|月|年|時|分|秒)|定期的|ごとに|たびに"),
    ("起点 (から)", r"(?<=[\d年月日時分秒週件])から"), ("終点 (まで)", r"(?<=[\d年月日時分秒週件])まで"),
]
TOKEN = re.compile("|".join(
    [r"(?P<url>https?://[^\s)>\"'、。」]+)", r"(?P<word>[A-Za-z][A-Za-z0-9_.+#/-]*)", r"(?P<num>\d[\d,]*(?:\.\d+)*)"]
    + [f"(?P<m{i}>{p})" for i, (_, p) in enumerate(MARKERS)]))
KANJI_DIGITS = str.maketrans("一二三四五六七八九", "123456789")


def markers(text):
    """表記の違いを吸収してから、意味に関わる語を数える。"""
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("ひとつ", "1つ").replace("ふたつ", "2つ")
    text = re.sub(r"(?<![一-龥])[一二三四五六七八九](?=つ|回|件|個|台|人|種類|段階)", lambda m: m.group().translate(KANJI_DIGITS), text)
    text = re.sub(r"(?<=[がは])なければ(?![なりい])", "ない場合", text)
    found = Counter()
    for m in TOKEN.finditer(text):
        kind, value = m.lastgroup, m.group()
        if kind == "num":
            found[f"数値 {value.replace(',', '').rstrip('.')}"] += 1
        elif kind in ("url", "word"):
            found[f"{'URL' if kind == 'url' else '英字'} {value.rstrip('.-/')}"] += 1
        else:
            found[MARKERS[int(kind[1:])][0]] += 1
    return found


def split(text):
    """(コードブロックのリスト, [(行, 文)]) を返す。"""
    text = text.replace("\r\n", "\n")
    blocks = []

    def keep(m):
        blocks.append(m.group().strip())
        return "\n" * m.group().count("\n")

    text = re.sub(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]*\1[`~]*[ \t]*$|\Z)", keep, text, flags=re.S | re.M)
    units = []
    for no, line in enumerate(text.split("\n"), 1):
        line = re.sub(r"^\s*(?:[-*+]|\d+\.)\s+|[`*]", "", line)
        units += [(no, s.strip()) for s in re.findall(r"[^。]+。?", line) if s.strip()]
    return blocks, units


def compare(before, after):
    """(原文の行, 修正後の行, 原文, 修正後, 減った語, 増えた語) のリストを返す。"""
    blocks_a, a = split(before)
    blocks_b, b = split(after)
    result = []
    matcher = difflib.SequenceMatcher(None, [s for _, s in a], [s for _, s in b], autojunk=False)
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            continue
        pairs = [(a[i1:i2], b[j1:j2])]
        if i2 - i1 == j2 - j1:  # 文の数が同じなら 1 文ずつ比べる
            pairs = [([x], [y]) for x, y in zip(a[i1:i2], b[j1:j2])]
        for old, new in pairs:
            text_a, text_b = ("".join(s for _, s in part) for part in (old, new))
            ca, cb = markers(text_a), markers(text_b)
            if ca != cb:
                result.append((old[0][0] if old else None, new[0][0] if new else None,
                               text_a, text_b, ca - cb, cb - ca))
    if Counter(blocks_a) != Counter(blocks_b):
        result.append((None, None, "", "", Counter({"コードブロック (内容が変わったもの)": sum((Counter(blocks_a) - Counter(blocks_b)).values())}),
                       Counter({"コードブロック (内容が変わったもの)": sum((Counter(blocks_b) - Counter(blocks_a)).values())})))
    return result


def names(counter):
    return "、".join(k if n == 1 else f"{k} ×{n}" for k, n in counter.items() if n)


def show(item):
    line_a, line_b, text_a, text_b, lost, gained = item
    out = [f"原文 {line_a or '-'} 行 → 修正後 {line_b or '-'} 行"]
    if names(lost):
        out.append(f"  減った語: {names(lost)}")
    if names(gained):
        out.append(f"  増えた語: {names(gained)}")
    if text_a or text_b:
        out += [f"  - {text_a or '(なし)'}", f"  + {text_b or '(なし)'}"]
    return "\n".join(out)


def head_version(path):
    path = path.resolve()
    r = subprocess.run(["git", "show", f"HEAD:./{path.name}"], cwd=path.parent, capture_output=True)
    if r.returncode:
        raise OSError(f"Git の HEAD から読み取れません: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8-sig")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="推敲の前後で意味に関わる語の増減を調べる")
    p.add_argument("files", nargs="+", type=Path, help="対象だけ、または 原文 修正後")
    args = p.parse_args()
    if len(args.files) > 2:
        p.error("ファイルは 1 つか 2 つ指定する")
    try:
        after = args.files[-1].read_text(encoding="utf-8-sig")
        before = args.files[0].read_text(encoding="utf-8-sig") if len(args.files) == 2 else head_version(args.files[0])
    except (OSError, UnicodeDecodeError) as e:
        print(e, file=sys.stderr)
        return 2
    items = compare(before, after)
    for item in items:
        print(show(item))
    print(f"確認する箇所 {len(items)} 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
