#!/usr/bin/env python3
"""日本語の技術文書を検査する。手動の検査と Claude Code のフックで同じ規則を使う。

使い方:
  python jp_lint.py [--spec] ファイル...   ERROR があれば終了コード 1
  python jp_lint.py --hook                 PostToolUse フック。イベント JSON を標準入力から読む

ERROR は文脈によらず直す表記、WARN は文脈を見て判断する候補。
フックは ERROR のときだけ差し戻し (終了コード 2)、WARN は参考情報として渡す。
コード、URL、引用 (行頭の >)、フロントマターは検査しない。
検査から外す方法:
  文書内     <!-- jp-lint-disable --> から <!-- jp-lint-enable --> まで
  プロジェクト  .it-pro-writing-jp/allow.txt に、直さない語を 1 行に 1 つ書く
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PROSE = {".md", ".mdx", ".txt"}
# 文の長さなどは見ず、ERROR の語だけを探す形式
RESOURCE = {".json", ".yaml", ".yml", ".po", ".strings", ".html", ".vue", ".tsx", ".jsx"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", "vendor"}
MASK = "\ufffc"
HOOK_LIMIT = 20

JA = "ぁ-んァ-ヶー一-龥々"
SYSTEM = "(?:サーバー?|サービス|システム|アプリ(?:ケーション)?|インスタンス|コンテナー?|プロセス|仮想マシン|VM|Windows|Linux|PC)"

# (正規表現, 直し方)
ERRORS = [
    (r"情報(?:もれ|漏れ)", "情報漏えい"),
    (r"漏洩", "漏えい"),
    (r"改竄", "改ざん"),
    (r"復号化", "復号"),
    (r"レポジトリ", "リポジトリ"),
    (r"本人確かめ", "本人確認"),
    (r"(?<=[てで])下さい", "ください"),
    (r"出来(?=る|ます|ない|ません|た|ました)", "でき"),
]
TERMS = [
    (r"(?<=の)確かめ(?=[をがはの])", "確認 (動詞の「確かめる」は可)"),
    (SYSTEM + r"[をの]立ち上げ", "起動"),
    (r"セキュリティ(?:上)?の弱点", "脆弱性"),
    (r"(?:サーバ|ユーザ|ブラウザ|フォルダ|パラメータ|コンピュータ|ヘッダ|フッタ|レイヤ|エディタ|ドライバ)(?!ー)", "語尾に「ー」を付ける"),
    (r"メモリー|セキュリティー|プロパティー|カテゴリー|ディレクトリー", "語尾の「ー」を付けない"),
    (r"(?<=[てで])頂(?=く|き|け)", "いただ"),
    (r"マスター?[/・]スレーブ", "プライマリ/セカンダリ"),
    (r"ハングアップ|ハングする", "応答しなくなる"),
    (r"アクセス・トークン|シングル・サインオン|エンド・ツー・エンド|ダイアログ・ボックス", "中黒を入れない"),
]
STYLE = [
    (r"(?:ない|なく)(?:わけで)?は(?:あり(?:ません)|ない)|ないわけでは|ないことは(?:ない|ありません)", "二重否定。肯定形で書く"),
    (r"することが(?:でき|可能)", "冗長。「〜できる」にする"),
    (r"させていただ", "許可を得る行為でなければ「〜します」にする"),
    (r"してもよろしいですか", "「〜しますか?」にする"),
    (r"結論から(?:言う|いう)と|以下で(?:詳しく)?(?:解説|説明|紹介)し|(?:深く)?掘り下げ(?:て|ます)|見ていきましょう", "文章の進行を実況している。削る"),
    (r"魔法のよう|画期的|シームレス|ゲームチェンジャー|革新的|圧倒的", "誇張。具体的な挙動か数値で書く"),
    (r"と言えるでしょう|と言っても過言では|鍵となり?ます?|包括的な", "AI に多い定型句。言いたい事実を書く"),
    (r"(?:です|ます|ください|とおり)\s*[::]\s*$", "文末のコロン。「。」で終える"),
]
NOTATION = [
    (r"[（）［］？！：]", "半角にする"),
    (r"[Ａ-Ｚａ-ｚ０-９]+", "半角にする"),
    (r"[ｦ-ﾟ]+", "全角カタカナにする"),
    (rf"[{JA}](?=[A-Za-z0-9])|[A-Za-z](?=[{JA}])|[0-9](?=[{JA}])(?![つ])", "全角と半角の間に半角スペースを入れる"),
    (r"(?<![ァ-ヶー])[ァ-ヶー]{2,} [ァ-ヶー]{2,}", "カタカナ複合語にスペースを入れない"),
]
VAGUE = [(r"適宜|適切に|速やかに|可能な限り|原則として|など|等(?=[のをがはに、。])|十分(?:な|に)|必要に応じて", "仕様書では範囲・条件・数値を書く")]


def compiled(rules):
    return [(re.compile(p, re.M), fix) for p, fix in rules]


ERRORS, TERMS, STYLE, NOTATION, VAGUE = map(compiled, (ERRORS, TERMS, STYLE, NOTATION, VAGUE))


def blank(m):
    """行番号と桁を保つため、改行以外を同じ長さの記号に置き換える。"""
    return re.sub(r"[^\n]", MASK, m.group())


def mask(text, prose, allow):
    text = re.sub(r"<!-- jp-lint-disable -->.*?(?:<!-- jp-lint-enable -->|\Z)", blank, text, flags=re.S)
    if prose:
        text = re.sub(r"\A---\n.*?\n---$", blank, text, flags=re.S | re.M)
        text = re.sub(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]*\1[`~]*[ \t]*$|\Z)", blank, text, flags=re.S | re.M)
        text = re.sub(r"<!--.*?-->", blank, text, flags=re.S)
        text = re.sub(r"(`+)(?!`).+?(?<!`)\1(?!`)", blank, text)
        text = re.sub(r"^[ \t]*>[^\n]*", blank, text, flags=re.M)
        text = re.sub(r"(?<=\])\([^)\n]*\)", blank, text)
    text = re.sub(r"https?://[^\s)>\"'、。」]+", blank, text)
    for word in allow:
        text = re.sub(re.escape(word), blank, text)
    return text


def find_up(start, name):
    for d in [start, *start.parents]:
        if (d / name).exists():
            return d / name
    return None


def load_allow(path):
    f = find_up(path.resolve().parent, ".it-pro-writing-jp/allow.txt")
    if not f:
        return []
    words = (line.strip() for line in f.read_text(encoding="utf-8-sig").splitlines())
    return sorted((w for w in words if w and not w.startswith("#")), key=len, reverse=True)


def check_sentences(text):
    """1 文の長さ、読点、漢字の連続を見る。見出しと表は対象にしない。"""
    for no, line in enumerate(text.split("\n"), 1):
        if re.match(r"\s*(?:#|\|)", line):
            continue
        body = re.sub(r"^\s*(?:[-*+]|\d+\.)\s+|\*\*", "", line)
        body = re.sub(MASK + "+", MASK * 5, body)
        for s in re.split(r"[。?!？！]", body):
            s = s.strip()
            if not re.search(f"[{JA}]", s):
                continue
            if len(s) > 100:
                yield no, 1, "W", s[:20] + "...", f"1 文が {len(s)} 字。100 字以内に分ける"
            # 語を並べただけの読点 (直前の区切りにひらがながない) は数えない
            commas = sum(bool(re.search("[ぁ-ん]", part)) for part in s.split("、")[:-1])
            if commas > 3:
                yield no, 1, "W", s[:20] + "...", f"読点が {commas} 個。文を分けるか箇条書きにする"
        for m in re.finditer(r"[一-龥々]{7,}", line):
            yield no, m.start() + 1, "W", m.group(), "漢字が 7 字以上続く。助詞を補う (固有名詞は可)"


def lint(text, suffix, allow=(), spec=False):
    """(行, 桁, レベル, 該当箇所, 直し方) のリストを返す。"""
    prose = suffix in PROSE
    text = mask(text.replace("\r\n", "\n"), prose, allow)
    found = []
    groups = [("E", ERRORS)]
    if prose:
        groups += [("W", TERMS), ("W", STYLE), ("W", NOTATION)]
        if spec:
            groups.append(("W", VAGUE))
    for level, rules in groups:
        for rx, fix in rules:
            for m in rx.finditer(text):
                start = text.rfind("\n", 0, m.start()) + 1
                hit = m.group()
                if len(hit) == 1:
                    hit = text[m.start():m.start() + 2].strip()
                found.append((text.count("\n", 0, m.start()) + 1, m.start() - start + 1, level, hit, fix))
    if prose:
        found += check_sentences(text)
    return sorted(found)


def show(item):
    line, col, level, hit, fix = item
    return f"{line}:{col} {'ERROR' if level == 'E' else 'WARN'} 「{hit}」 → {fix}"


def edited_lines(text, tool_input):
    """Edit で書き換えた行の集合。Write のときや特定できないときは None (全体が対象)。"""
    new = (tool_input.get("new_string") or "").replace("\r\n", "\n")
    if not new.strip():
        return None
    text = text.replace("\r\n", "\n")
    lines, pos = set(), text.find(new)
    while pos >= 0:
        first = text.count("\n", 0, pos) + 1
        lines.update(range(first, first + new.count("\n") + 1))
        pos = text.find(new, pos + len(new))
    return lines or None


def run_textlint(path):
    """JP_LINT_TEXTLINT=1 のときだけ、プロジェクトの textlint を実行する。"""
    if os.environ.get("JP_LINT_TEXTLINT") != "1":
        return ""
    bin_dir = find_up(path.resolve().parent, "node_modules/.bin")
    exe = bin_dir and shutil.which("textlint", path=str(bin_dir))
    if not exe:
        return ""
    r = subprocess.run([exe, str(path)], capture_output=True, text=True, encoding="utf-8",
                       errors="replace", cwd=bin_dir.parent.parent)
    return (r.stdout + r.stderr).strip() if r.returncode else ""


def hook():
    event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    tool_input = event.get("tool_input") or {}
    path = Path(tool_input.get("file_path") or "")
    suffix = path.suffix.lower()
    if suffix not in PROSE | RESOURCE or not path.is_file() or SKIP_DIRS & set(path.parts):
        return 0
    text = path.read_text(encoding="utf-8-sig")
    items = lint(text, suffix, load_allow(path))
    lines = edited_lines(text, tool_input)
    if lines is not None:
        items = [i for i in items if i[0] in lines]
    items.sort(key=lambda i: i[2])  # ERROR を先に出す
    report = [show(i) for i in items[:HOOK_LIMIT]]
    if len(items) > HOOK_LIMIT:
        report.append(f"ほか {len(items) - HOOK_LIMIT} 件")
    extra = run_textlint(path)
    if extra:
        report.append("[textlint]\n" + extra)
    if not report:
        return 0
    body = f"日本語の検査結果: {path}\n" + "\n".join(report)
    if extra or any(i[2] == "E" for i in items):
        print(body + "\nERROR と textlint の指摘を直す。WARN は文脈を見て判断し、正しい表記なら直さない。", file=sys.stderr)
        return 2
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse",
        "additionalContext": body + "\nどれも候補。文脈を見て判断し、正しい表記なら直さない。",
    }}, ensure_ascii=False))
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="日本語の技術文書を検査する")
    p.add_argument("files", nargs="*", type=Path)
    p.add_argument("--hook", action="store_true", help="PostToolUse フックとして動かす")
    p.add_argument("--spec", action="store_true", help="仕様書の曖昧語も検査する")
    args = p.parse_args()
    if args.hook:
        return hook()
    if not args.files:
        p.error("ファイルを指定する")
    errors = warns = 0
    for path in args.files:
        for item in lint(path.read_text(encoding="utf-8-sig"), path.suffix.lower(), load_allow(path), args.spec):
            print(f"{path}:{show(item)}")
            errors += item[2] == "E"
            warns += item[2] == "W"
    print(f"ERROR {errors} 件 / WARN {warns} 件")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
