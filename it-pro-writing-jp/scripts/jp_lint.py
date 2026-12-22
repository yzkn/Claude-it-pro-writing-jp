#!/usr/bin/env python3
"""日本語の技術文書をチェックする。手動のチェックと Claude Code のフックで同じ規則を使う。

使い方:
  python jp_lint.py [--spec] [--base aws|gcp] ファイル...   ERROR があれば終了コード 1、読み取れないファイルがあれば 2
  python jp_lint.py --hook                 PostToolUse フック。イベント JSON を標準入力から読む

ERROR は文脈によらず直す表記、WARN は文脈を見て判断する候補。
フックは ERROR のときだけ差し戻し (終了コード 2)、WARN は参考情報として渡す。
コード、URL、引用 (行頭の >)、フロントマターはチェックしない。
チェックの対象から外す方法:
  文書内     <!-- jp-lint-disable --> から <!-- jp-lint-enable --> まで
  プロジェクト  .it-pro-writing-jp/allow.txt に、直さない語を 1 行に 1 つ書く
基準 (references/cloud-vendors.md):
  既定は microsoft。--base か .it-pro-writing-jp/base.txt に aws か gcp を書くと、長音などの表記を各社の資料に合わせる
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
SKIP_ANYWHERE = {"node_modules", ".git"}
SKIP_IN_PROJECT = {"dist", "build", "vendor"}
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
    # 「お金を下さい」のように、本来の動詞として使う場合は対象にしない
    (r"(?:(?<=[てで])|ご[一-龥々]{2,4}|お[一-龥々][一-龥々いきしちりみびえけせめれべわらか]{0,6}[いきしちりみびえけせめれべ])下さい", "ください"),
    (r"出来(?=[るれたてず]|ま[すせし]|な[いかくけ])", "でき"),
]
TERMS = [
    (r"(?<=の)確かめ(?=[をがはの])", "確認 (動詞の「確かめる」は可)"),
    (SYSTEM + r"[をの]立ち上げ", "起動"),
    (r"セキュリティ(?:上)?の弱点", "脆弱性"),
    (r"メモリー|セキュリティー|プロパティー|カテゴリー|ディレクトリー", "語尾の「ー」を付けない"),
    (r"(?<=[てで])頂(?=く|き|け)", "いただ"),
    (r"マスター?[/・]スレーブ", "プライマリ/セカンダリ"),
    (r"ハングアップ|ハングする", "応答しなくなる"),
    (r"アクセス・トークン|シングル・サインオン|エンド・ツー・エンド|ダイアログ・ボックス", "中黒を入れない"),
]
# references/glossary.md の 3 節 (直訳しやすい語) に対応する。3 節にない語も一部含む。
# 一般語として正しい使い方 (命名規則、秘密鍵、第 2 版など) があるため、IT の文脈と分かる組み合わせだけを見る
LITERAL = [
    (r"版管理|版番号|版を(?:上げ|下げ|固定|指定|更新)|(?:新しい|古い|前の)版(?=[をがはにで])", "バージョン"),
    (r"別窓|小窓|(?<![出天])窓(?=を[開閉]|が[開閉]|の(?:サイズ|位置|大きさ))", "ウィンドウ"),
    (r"(?<![りしい切差払揺取])戻し(?=[をがは]|作業|手順)", "リバート / ロールバック / 復元 (「切り戻し」「差し戻し」は可)"),
    (r"枝(?=を(?:切|作|削除|マージ|統合)|に(?:切り替|コミット|プッシュ|マージ)|名)|(?:作業|開発|機能|本番|既定|元)の枝", "ブランチ"),
    (r"(?:データベース|DB|SQL) ?の表|表(?:定義|名)(?=[をがはのに、。])|表を結合", "テーブル"),
    (r"(?:コード|ソース|Git ?|パッケージ|共有|中央|リモート)の?保管庫|保管庫を(?:作|クローン|複製)|置き場", "リポジトリ / 保存先 / ストレージ"),
    (r"索引(?=を(?:作成|張|貼|付|再構築|削除)|付け|化)|(?:データベース|DB ?|検索|列)の索引", "インデックス"),
    (r"書庫", "ライブラリ / アーカイブ"),
    (r"道具(?!立て)", "ツール"),
    (r"台本(?=を(?:実行|走らせ|書[いきく])|ファイル)|(?:シェル|起動|配置|ビルド|移行|変換|生成)の?台本", "スクリプト"),
    (r"掃除", "クリーンアップ / 後処理 / 削除"),
    (r"(?:ファイアウォール|アラート|lint ?|リンター|ESLint ?|ルーティング|転送|受信|送信|インバウンド|アウトバウンド|検出|フィルター|ライフサイクル)の?規則",
     "ルール (画面の表記が「規則」なら合わせる)"),
    (r"(?:ヘルス|死活|型|構文|状態|整合性)の?検査|検査(?:スクリプト|フック|ツール|コマンド)", "チェック / lint"),
    (r"(?:使用|利用|適用)場面|テストの?場面", "ユースケース / 用途 / テストシナリオ"),
    (r"偽物|偽の?(?:オブジェクト|実装|サーバー|データ|関数|クラス|応答|レスポンス)", "モック / スタブ / ダミー"),
    (r"(?:API ?|システム|モジュール|クラス|ライブラリ)の?窓口|窓口(?:クラス|関数|モジュール|API)", "インターフェイス / エンドポイント"),
    (r"(?<![名表荷値門切入落改])札(?=を(?:付け|貼|外)|付け)|(?:状態|ステータス|リリース)の札", "タグ / ラベル / バッジ"),
    (r"秘密(?:値|変数|管理|ストア)|(?:API ?|クライアント|接続)の秘密(?![鍵保])", "シークレット (「秘密鍵」は可)"),
    (r"(?:API|主|外部|一意|複合|ライセンス|レジストリ|アクセス|プロダクト|SSH|ソート|辞書の|マップの) ?鍵", "キー (「公開鍵」「秘密鍵」は可)"),
    (r"埋め込み(?:モデル|ベクトル|表現)|(?:ベクトル|テキスト|文章|単語)の埋め込み", "エンベディング (Microsoft 製品の表記に合わせる文書は可)"),
    (r"埋め込み(?:システム|機器|ソフトウェア)", "組み込み"),
    (r"私有(?!財産|地)", "プライベート"),
    (r"組立|(?:コード|ソース|プログラム|アプリ|イメージ|パッケージ|プロジェクト|バイナリ)(?:を|の)組み立て", "ビルド"),
    # 以下は Web で報告された例
    (r"(?:Docker|コンテナー?|OCI|ベース|ディスク) ?の?画像", "イメージ"),
    (r"デプロイを打", "デプロイする"),
    (r"(?:本番|ステージング|検証)(?:環境)?[にへ]配置(?=し|す)", "デプロイ (ファイルを置く意味なら可)"),
    (r"作業木|(?:main|master) ?の?(?:木|幹)", "ワークツリー / main ブランチ"),
    (r"(?:if|else|switch|case|条件) ?の枝", "分岐"),
    (r"コンテキスト窓|文脈の窓|窓の飽和", "コンテキストウィンドウ"),
    (r"登録表", "レジストリ"),
]
TERMS += [(p, "直訳。" + fix) for p, fix in LITERAL]
STYLE = [
    (r"(?:ない|なく)(?:わけで)?は(?:あり(?:ません)|ない)|ないわけでは|ないことは(?:ない|ありません)", "二重否定。肯定形で書く"),
    (r"することが(?:でき|可能)", "冗長。「〜できる」にする"),
    (r"させていただ", "許可を得る行為でなければ「〜します」にする"),
    (r"してもよろしいですか", "「〜しますか?」にする"),
    (r"結論から(?:言う|いう)と|以下で(?:詳しく)?(?:解説|説明|紹介)し|(?:深く)?掘り下げ(?:て|ます)|見ていきましょう", "文章の進行を実況している。削る"),
    (r"魔法のよう|画期的|シームレス|ゲームチェンジャー|革新的|圧倒的|革命的|爆速|劇的に", "誇張。具体的な挙動か数値で書く"),
    (r"と言えるでしょう|と言っても過言では|に他な(?:らない|りません)|鍵となり?ます?|包括的な", "AI に多い定型句。言いたい事実を書く"),
    (r"(?:です|ます|ください|とおり)\s*[::]\s*$", "文末のコロン。「。」で終える"),
    # 以下は references/ai-patterns.md (Claude 語) に対応する
    (r"ここで(?:大事|重要)なのは|注目すべき(?:は|点は)|正直に(?:言う|いう)と", "中身のない前置き。削っても情報が減らなければ削る"),
    (r"おっしゃる(?:通り|とおり)|素晴らしい(?:ご?質問|指摘)|(?:良い|いい)(?:質問|指摘)ですね|ご質問ありがとうございます"
     r"|参考になれば幸いです|お役に立てれば|いかがでしたでしょうか|いかがでしたか", "チャットの応答の名残。文書では削る"),
    (r"静かに(?:失敗|壊れ|落ち|止ま|無視)|黙って(?:失敗|無視|捨て|消え)|開かれた問い|耐荷重|荷重を支え|深掘り"
     r"|ファーストクラスの|箱から出してすぐ", "英語の直訳。資料にない事実を足さずに、日本語の言い方にする"),
    (r"を可能にし(?:ます|ている|ています|た|ました)", "物が主語の直訳。「〜で…できるようになる」にする"),
    (r"(?:データ|数字|数値|コード|ログ|結果|テスト)が(?:[^。、\n]{1,8}を)?(?:語[らりるれろっ]|物語|叫|囁|ささや|教えてくれ)", "擬人化。起きたことを書く"),
    (r"羅針盤|道しるべ|車の両輪|潤滑油|架け橋|時間を溶か", "使い古された比喩。事実か数値で書く"),
    (r"一概には言えません|ケースバイケース|場合によりますが", "根拠のない保険。何によって変わるかを書く"),
    # 英語の文書には当てないよう、日本語と隣り合うダッシュだけを見る
    (rf"(?<=[{JA}、。」])\s*(?:[—―]+|─{{2,}})|(?:[—―]+|─{{2,}})\s*(?=[{JA}「])", "ダッシュで文をつながない。句読点か助詞でつなぐ"),
]
NOTATION = [
    (r"[（）［］？！：／]", "半角にする"),
    (r"[Ａ-Ｚａ-ｚ０-９]+", "半角にする"),
    (r"[ｦ-ﾟ]+", "全角カタカナにする"),
    (rf"[{JA}](?=[A-Za-z0-9])|[A-Za-z](?=[{JA}])|[0-9](?=[{JA}])(?![つ])", "全角と半角の間に半角スペースを入れる"),
    (r"(?<![ァ-ヶー])[ァ-ヶー]{2,} [ァ-ヶー]{2,}", "カタカナ複合語にスペースを入れない"),
]
VAGUE = [(r"適宜|適切に|速やかに|可能な限り|原則として|など|等(?=[のをがはに、。])|十分(?:な|に)|必要に応じて", "仕様書では範囲・条件・数値を書く")]

# 基準ごとに変わる表記 (references/cloud-vendors.md の 2 節)
BASES = ("microsoft", "aws", "gcp")
BY_BASE = {
    "microsoft": [
        (r"(?:サーバ|ユーザ|ブラウザ|フォルダ|パラメータ|コンピュータ|コンテナ|ヘッダ|フッタ|レイヤ|エディタ|ドライバ|フィルタ|プロバイダ)(?!ー|ビリティ|リング|ライズ|ード)", "語尾に「ー」を付ける"),
    ],
    "aws": [
        (r"(?:サーバ|ユーザ|プロバイダ)(?!ー|ビリティ|リング|ライズ|ード)", "AWS の表記は語尾に「ー」を付ける"),
        (r"コンテナー|パラメーター|フォルダー|エディター|バッファー|インターフェース",
         "AWS の表記にする (コンテナ、パラメータ、フォルダ、エディタ、バッファ、インターフェイス)"),
        (r"既定(?=値|の)", "AWS の表記にする (デフォルト)"),
    ],
    "gcp": [
        (r"(?:サーバ|ユーザ)(?!ー|ビリティ|リング|ライズ|ード)", "Google Cloud の表記は語尾に「ー」を付ける"),
        (r"コンテナー|パラメーター|フォルダー|クラスター|フィルター|プロバイダー|コンピューター|エディター|バッファー|インターフェイス",
         "Google Cloud の表記にする (語尾の「ー」を付けない。インターフェース)"),
        (r"既定(?=値|の)", "Google Cloud の表記にする (デフォルト)"),
    ],
}
# Google Cloud の資料は丸括弧が全角で、カタカナ複合語の区切りが語によって違う
NOTATION_GCP = [(p.replace("（）", ""), fix) for p, fix in NOTATION if "カタカナ複合語" not in fix]


def compiled(rules):
    return [(re.compile(p, re.M), fix) for p, fix in rules]


ERRORS, TERMS, STYLE, NOTATION, VAGUE, NOTATION_GCP = map(compiled, (ERRORS, TERMS, STYLE, NOTATION, VAGUE, NOTATION_GCP))
BY_BASE = {k: compiled(v) for k, v in BY_BASE.items()}


def blank(m):
    """行番号と桁を保つため、改行以外を同じ長さの記号に置き換える。"""
    return re.sub(r"[^\n]", MASK, m.group())


def mask_indented_code(text):
    """空行の後で 4 字以上字下げした行をコードとみなす。リストの中では項目の本文の位置から数える。"""
    lines, stack, after_blank, in_code = text.split("\n"), [], True, False
    for i, line in enumerate(lines):
        if not line.strip() or line.startswith(MASK):
            after_blank = True
            continue
        wide = line.expandtabs(4)
        indent = len(wide) - len(wide.lstrip())
        item = re.match(r"(?:[-*+]|\d+[.)])\s+|\[\^[^\]]+\]:", wide.lstrip())
        while (after_blank or item) and stack and indent < stack[-1]:
            stack.pop()
        in_code = (after_blank or in_code) and indent >= (stack[-1] if stack else 0) + 4
        if in_code:
            lines[i] = MASK * len(line)
        elif item:
            stack.append(indent + (4 if item.group().startswith("[") else len(item.group())))
        after_blank = False
    return "\n".join(lines)


def mask(text, suffix, allow):
    prose = suffix in PROSE
    if prose:
        text = re.sub(r"\A---\n.*?\n---$", blank, text, flags=re.S | re.M)
        text = re.sub(r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?(?:^[ \t]*\1[`~]*[ \t]*$|\Z)", blank, text, flags=re.S | re.M)
        if suffix == ".md":
            text = mask_indented_code(text)
        text = re.sub(r"(`+)(?!`).+?(?<!`)\1(?!`)", blank, text)
    # コードの中に書いた除外コメントを指定とみなさないよう、コードを除いてから調べる
    text = re.sub(r"<!-- jp-lint-disable -->.*?(?:<!-- jp-lint-enable -->|\Z)", blank, text, flags=re.S)
    if prose:
        text = re.sub(r"<!--.*?-->", blank, text, flags=re.S)
        text = re.sub(r"^[ \t]*(?:(?:[-*+]|\d+[.)])[ \t]+)*>[^\n]*", blank, text, flags=re.M)
        text = re.sub(r"^[ \t]*\[(?!\^)[^\]\n]+\]:[ \t]*(?:<[^>\n]*>|\S+)(?=[ \t]*(?:$|[\"'(]))", blank, text, flags=re.M)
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


def read(path):
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise OSError(f"{path} を読み取れません: 文字コードが UTF-8 ではありません") from None
    except OSError as e:
        raise OSError(f"{path} を読み取れません: {e.strerror or e}") from None


def load_allow(path):
    f = find_up(path.resolve().parent, ".it-pro-writing-jp/allow.txt")
    if not f:
        return []
    words = (line.strip() for line in read(f).splitlines())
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


BOLD_ITEM = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+\*\*[^*\n]+\*\*\s*[:：]")
EMOJI = re.compile("[\u2705\u274c\u2714\u2728\U0001F300-\U0001FAFF]")
HAS_JA = re.compile(f"[{JA}]")
CONNECTIVE = re.compile(r"^(?:また|さらに|加えて|これにより|したがって|一方で|そのため|その結果|結果として)(?:、|,|\s)")
BOLD_RUN = 3


def check_patterns(text):
    """文と段落の型を見る。日本語を含む行だけを対象にし、英語の文書には当てない。"""
    lines = text.split("\n")
    for no, line in enumerate(lines, 1):
        if HAS_JA.search(line):
            for m in EMOJI.finditer(line):
                yield no, m.start() + 1, "W", m.group(), "絵文字を使わない"
    run = []
    for no, line in enumerate(lines + [""], 1):
        if BOLD_ITEM.match(line) and HAS_JA.search(line):
            run.append(no)
            continue
        if len(run) >= BOLD_RUN:
            yield run[0], 1, "W", "**", f"箇条書きの {len(run)} 項目が太字の見出しで始まる。太字は用語の定義と警告だけにする"
        run = []
    prev = False  # 直前の文が接続詞で始まったか。段落が変わるとリセットする
    for no, line in enumerate(lines, 1):
        if not line.strip() or re.match(r"\s*(?:#|\||[-*+]\s|\d+\.\s)", line):
            prev = False
            continue
        for s in re.split(r"(?<=[。?!？！])", line):
            s = s.strip()
            if not s:
                continue
            cur = bool(CONNECTIVE.match(s))
            if cur and prev:
                yield no, line.find(s) + 1, "W", s[:10], "2 文続けて接続詞で始まる。論理が飛ぶ箇所だけに残す"
            prev = cur


def load_base(path):
    """.it-pro-writing-jp/base.txt の最初の語。無いか不正なら microsoft。"""
    f = find_up(path.resolve().parent, ".it-pro-writing-jp/base.txt")
    if not f:
        return "microsoft"
    words = [w for line in f.read_text(encoding="utf-8-sig").splitlines() for w in line.split() if not line.startswith("#")]
    return words[0].lower() if words and words[0].lower() in BASES else "microsoft"


def lint(text, suffix, allow=(), spec=False, base="microsoft"):
    """(行, 桁, レベル, 該当箇所, 直し方) のリストを返す。"""
    prose = suffix in PROSE
    text = mask(text.replace("\r\n", "\n"), suffix, allow)
    found = []
    groups = [("E", ERRORS)]
    if prose:
        groups += [("W", TERMS), ("W", BY_BASE[base]), ("W", STYLE), ("W", NOTATION_GCP if base == "gcp" else NOTATION)]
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
        found += check_patterns(text)
    return sorted(found)


def show(item):
    line, col, level, hit, fix = item
    return f"{line}:{col} {'ERROR' if level == 'E' else 'WARN'} 「{hit}」 → {fix}"


def edited_lines(text, tool_input):
    """Edit で書き換えた行の集合。文字を削除しただけなら空。Write のときや特定できないときは None (全体が対象)。"""
    if tool_input.get("new_string") is None:
        return None
    new = tool_input["new_string"].replace("\r\n", "\n")
    if not new.strip():
        return set()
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


def skipped(path, event):
    """生成物と外部のコードか。dist などは、プロジェクトより上の階層にある同名のフォルダーを無視する。"""
    path = path.resolve()
    if SKIP_ANYWHERE & set(path.parts):
        return True
    git = find_up(path.parent, ".git")
    for root in (os.environ.get("CLAUDE_PROJECT_DIR"), event.get("cwd"), git and git.parent):
        if root and path.is_relative_to(Path(root).resolve()):
            return bool(SKIP_IN_PROJECT & set(path.relative_to(Path(root).resolve()).parts[:-1]))
    return False


def notify(message):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PostToolUse", "additionalContext": message}}, ensure_ascii=False))
    return 0


def hook():
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except ValueError as e:
        print(f"フックの入力を読み取れません: {e}", file=sys.stderr)
        return 1
    tool_input = event.get("tool_input") or {}
    path = Path(tool_input.get("file_path") or "")
    suffix = path.suffix.lower()
    if suffix not in PROSE | RESOURCE or not path.is_file() or skipped(path, event):
        return 0
    try:
        text, allow = read(path), load_allow(path)
    except OSError as e:
        return notify(f"日本語のチェックを省略しました。{e}")
    lines = edited_lines(text, tool_input)
    if lines is not None and not lines:
        return 0
    items = lint(text, suffix, allow, base=load_base(path))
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
    body = f"日本語のチェック結果: {path}\n" + "\n".join(report)
    if extra or any(i[2] == "E" for i in items):
        print(body + "\nERROR と textlint の指摘を直す。固有名詞、引用、契約書の語は直さずに報告する。WARN は文脈を見て判断し、正しい表記なら直さない。", file=sys.stderr)
        return 2
    return notify(body + "\nどれも候補。文脈を見て判断し、正しい表記なら直さない。")


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="日本語の技術文書をチェックする")
    p.add_argument("files", nargs="*", type=Path)
    p.add_argument("--hook", action="store_true", help="PostToolUse フックとして動かす")
    p.add_argument("--spec", action="store_true", help="仕様書の曖昧語もチェックする")
    p.add_argument("--base", choices=BASES, help="表記の基準。省略時は .it-pro-writing-jp/base.txt、無ければ microsoft")
    args = p.parse_args()
    if args.hook:
        return hook()
    if not args.files:
        p.error("ファイルを指定する")
    errors = warns = unread = 0
    for path in args.files:
        try:
            text, allow = read(path), load_allow(path)
        except OSError as e:
            print(e, file=sys.stderr)
            unread += 1
            continue
        for item in lint(text, path.suffix.lower(), allow, args.spec, args.base or load_base(path)):
            print(f"{path}:{show(item)}")
            errors += item[2] == "E"
            warns += item[2] == "W"
    print(f"ERROR {errors} 件 / WARN {warns} 件")
    if unread:
        print(f"読み取れないファイル {unread} 件", file=sys.stderr)
        return 2
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
