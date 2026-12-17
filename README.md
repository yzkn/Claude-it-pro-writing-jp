# it-pro-writing-jp

日本語の IT 技術文書を作成、校正、推敲、査読する Claude Code 用のスキルです。[Microsoft の日本語スタイルガイド](https://aka.ms/japanese-styleguide)を基準に、用語、表記、文の組み立てを整えます。

## 基準と例外

- 用語と表記は、Microsoft の日本語スタイルガイドと Microsoft Learn の日本語版を基準にします。
- カタカナ複合語だけは Microsoft の規則と異なり、`アクセストークン` のようにスペースを入れずに書きます。
- セキュリティの用語は IPA、調達と行政手続きの用語は官公庁の表記で補います。
- プロジェクトの用語集と既存の表記がある場合は、そちらを優先します。

このスキルは個人が作成したもので、Microsoft などの組織が認定したものではありません。

## 構成

```text
├── CLAUDE.md.snippet              # ~/.claude/CLAUDE.md に追記する内容 (任意)
├── settings.json.snippet          # 検査フックの設定 (任意)
├── it-pro-writing-jp/             # スキル本体
│   ├── SKILL.md                   # 優先順位、進め方、検査の手順
│   ├── references/
│   │   ├── notation.md            # スペース、記号、長音、漢字とひらがな
│   │   ├── style-rules.md         # 文法、敬語、仕様書、AI に多い癖
│   │   ├── glossary.md            # IT 用語辞書
│   │   ├── ux-writing-guidelines.md   # UI 文言と操作手順
│   │   └── extended-standards.md  # クラウド、API、アクセシビリティ、契約
│   └── scripts/
│       ├── jp_lint.py             # 日本語の検査 (手動とフックで共用)
│       ├── jp_diff.py             # 推敲の前後で意味に関わる語の増減を確認
│       └── extract_glossary.py    # 翻訳ファイルからの用語抽出
└── tests/                         # スクリプトのテスト
```

スクリプトの実行には Python 3.9 以降が必要です。追加のパッケージは使いません。

## インストール

1. `it-pro-writing-jp` フォルダーを `~/.claude/skills/` にコピーします。

   ```bash
   mkdir -p ~/.claude/skills
   cp -r it-pro-writing-jp ~/.claude/skills/
   ```

2. 普段の作業でもスキルを使わせる場合は、`CLAUDE.md.snippet` の内容を `~/.claude/CLAUDE.md` に追記します。

3. ファイルの編集時に自動で検査する場合は、`settings.json.snippet` の `PostToolUse` の項目を `~/.claude/settings.json` に追加します。既存のフックがある場合は、配列に要素を足します。macOS と Linux で `python` がない場合は、`python3` に変えます。

以前の版の `jp-lint-hook.sh` を登録している場合は、その設定を削除します。

## 検査

```bash
python it-pro-writing-jp/scripts/jp_lint.py README.md
python it-pro-writing-jp/scripts/jp_lint.py --spec 要件定義書.md
```

| レベル | 意味 | フックの動作 |
| :--- | :--- | :--- |
| `ERROR` | 文脈によらず直す表記 | 修正を求める |
| `WARN` | 文脈を見て判断する候補 | 参考情報として渡す |

- Markdown とテキストでは、用語、表記、文の長さを検査します。コード、URL、引用は除きます。
- JSON、YAML、HTML、Vue、TSX、JSX、`.po`、`.strings` では、`ERROR` の語だけを検査します。
- `Edit` の後は、変更した行だけを検査します。文字を削除しただけの場合は検査しません。
- フックは、`node_modules` と、プロジェクト内の `dist`、`build`、`vendor` にあるファイルを検査しません。
- 対応する文字コードは UTF-8 だけです。手動の検査では、`ERROR` があれば終了コード 1、読み取れないファイルがあれば 2 を返します。
- 直さない語は、プロジェクトの `.it-pro-writing-jp/allow.txt` に 1 行に 1つずつ書きます。プロジェクトの用語集 (`glossary.md`) は検査に反映されないので、検査で指摘される語を採用した場合はこちらにも書きます。
- 文書の一部を除くには、`<!-- jp-lint-disable -->` と `<!-- jp-lint-enable -->` で囲みます。
- 環境変数 `JP_LINT_TEXTLINT=1` を設定すると、プロジェクトにある textlint もフックから実行します。プロジェクト内のプログラムが動くため、信頼できるリポジトリだけで使ってください。

## 推敲の前後の比較

```bash
python it-pro-writing-jp/scripts/jp_diff.py 対象.md             # Git の HEAD と比べる
python it-pro-writing-jp/scripts/jp_diff.py 原文.md 修正後.md   # 2つのファイルを比べる
```

コミットしていない変更がある文書では、編集の前に原文を別のファイルに保存し、2つのファイルを比べてください。`HEAD` と比べると、以前の変更も混ざります。

数値、英字の語、否定、可能、推量、義務、許可、条件、範囲などが増減した文を一覧にします。出力は確認する候補で、誤りとは限りません。語の増減に表れない意味の変化は検出できません。

## テスト

```bash
python -m unittest discover tests
```

## ライセンス

[Apache License 2.0](LICENSE)
