#!/usr/bin/env python3
"""翻訳ファイル (.json / .po / .strings) から頻出する日本語の UI 用語を抽出し、Markdown の表で出力する。

使い方: python extract_glossary.py <ファイル>
出力はプロジェクト固有の用語なので、スキルの共通辞書ではなくプロジェクト側に保存する。
"""
import codecs
import json
import re
import sys
from collections import Counter
from pathlib import Path

ESCAPES = {"n": "\n", "t": "\t", "r": "\r"}


def read_text(path):
    raw = path.read_bytes()
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig")


def unescape(s):
    return re.sub(r"\\(.)", lambda m: ESCAPES.get(m.group(1), m.group(1)), s)


def from_json(text):
    def walk(obj):
        if isinstance(obj, dict):
            obj = list(obj.values())
        if isinstance(obj, list):
            for v in obj:
                yield from walk(v)
        elif isinstance(obj, str):
            yield obj
    return list(walk(json.loads(text)))


def from_po(text):
    """複数行と複数形を読む。未確定訳 (fuzzy) と廃止された訳 (#~) は除く。"""
    values = []
    for entry in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        if re.search(r"^#,.*\bfuzzy\b", entry, re.M):
            continue
        for m in re.finditer(r'^msgstr(?:\[\d+\])?((?:\s*"(?:[^"\\\n]|\\.)*")+)', entry, re.M):
            values.append(unescape("".join(re.findall(r'"((?:[^"\\\n]|\\.)*)"', m.group(1)))))
    return values


def from_strings(text):
    token = r'"((?:[^"\\]|\\.)*)"'
    text = re.sub(rf"({token})|/\*.*?\*/|//[^\n]*", lambda m: m.group(1) or "", text, flags=re.S)
    return [unescape(m.group(2)) for m in re.finditer(rf"{token}\s*=\s*{token}\s*;", text)]


READERS = {".json": from_json, ".po": from_po, ".strings": from_strings}


def ui_terms(values):
    values = (v.strip() for v in values)
    return [v for v in values if 2 <= len(v) <= 15 and "\n" not in v and re.search(r"[ぁ-んァ-ヶ一-龥]", v)]


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 1
    path = Path(sys.argv[1])
    reader = READERS.get(path.suffix.lower())
    if not reader:
        print("対応する形式は .json、.po、.strings です。", file=sys.stderr)
        return 1
    try:
        values = reader(read_text(path))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        print(f"{path} を読み取れません: {e}", file=sys.stderr)
        return 1
    print(f"## プロジェクトの UI 用語 (抽出元: {path.name})\n")
    print("| 表記 | 出現回数 |\n| :--- | ---: |")
    for term, count in Counter(ui_terms(values)).most_common(50):
        print(f"| {term.replace('|', chr(92) + '|')} | {count} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
