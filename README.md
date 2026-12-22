# it-pro-writing-jp

日本語の IT 技術文書を作成、推敲、査読する Claude Code 用のスキルです。[Microsoft の日本語スタイルガイド](https://aka.ms/japanese-styleguide)を基準に、用語、表記、文の組み立てを整えます。AWS や Google Cloud についての文書では、各社の日本語ドキュメントの表記に合わせます。

- README、手順書、仕様書、API リファレンス、技術記事、障害報告、UI 文言、エラーメッセージを、新規作成、校正、推敲、査読の 4 種類の作業で扱います。
- 英語の IT 用語を和語や漢字 1〜2 字に直訳した語 (「枝」「版」など) を、定着した用語 (「ブランチ」「バージョン」) に直します。
- チェックスクリプトをフックに登録すると、ファイルを編集するたびに用語と表記を調べます。

## 基準と例外

- 用語と表記は、Microsoft の日本語スタイルガイドと Microsoft Learn の日本語版を基準にします。
- カタカナ複合語だけは Microsoft の規則と異なり、`アクセストークン` のようにスペースを入れずに書きます。
- AWS や Google Cloud についての文書では、各社の日本語ドキュメントの表記 (長音、丸括弧、用語など) に合わせます。詳しくは `references/cloud-vendors.md` を参照してください。
- セキュリティの用語は IPA、調達と行政手続きの用語は官公庁の表記で補います。
- プロジェクトの用語集と既存の表記がある場合は、そちらを優先します。

このスキルは個人が作成したもので、Microsoft などの組織が認定したものではありません。

## ほかの日本語スキルとの違い

日本語の文章を扱う公開スキルには、[yomiyasu](https://github.com/nanaism/yomiyasu) と [tsuzuri](https://github.com/MaryCache/tsuzuri) もあります。yomiyasu は AI が書いた日本語の言い回しを推敲し、tsuzuri は一文ずつ執筆意図を記録しながら書きます。このスキルは、技術文書の用語と表記を基準のドキュメントにそろえます。3つは直す対象が違うため、文書の種類と目的で使い分けます。

次の比較は、2026 年 12 月 21 日時点の各リポジトリの README と `SKILL.md` に基づきます。

<!-- jp-lint-disable -->

| 項目 | it-pro-writing-jp | yomiyasu | tsuzuri |
| :--- | :--- | :--- | :--- |
| 目的 | IT 技術文書の用語と表記を、基準のドキュメントにそろえる | AI が書いた日本語の、不自然な比喩、曖昧な主述関係、不要な装飾を直す | 文章の要件と設計を決め、一文ずつ執筆意図と文機能を記録しながら書く |
| 主な対象 | README、手順書、仕様書、API リファレンス、UI 文言など | 技術記事、設計書、仕様書、PR の説明、社内レポートなど | 日本語の文章全般。ほかの人や AI が書いた文のレビューもする |
| 起動 | 技術文書の作成や推敲を頼むと、自動で使われる | 名前を出して頼んだときと、スキルを使った推敲をはっきり頼んだときだけ使われる | 「tsuzuri で書いて」のように頼んだときに使われる |
| 表記の基準 | Microsoft の日本語スタイルガイド。AWS と Google Cloud の文書は各社の日本語ドキュメント | README にスタイルガイドの指定はない | README にスタイルガイドの指定はない。校正辞書で表記を統一する |
| 長音、全角と半角 | 基準に合わせて直す | 原文のままにする | 校正辞書に従う |
| 直訳語 | 語ごとの表で、推奨する語と置き換えない文脈を示す | 直訳語を 5つの型に分けて判定し、その分野で定着した呼び名に直す | README に記述なし |
| 意味の保持の確認 | `jp_diff.py` で、意味に関わる語の増減を調べる | `yomiyasu_diff.py` で、数値、否定、助詞の入れ替わりなどを調べる | 各文が執筆意図を果たしているかを確認する |
| チェックとフック | `jp_lint.py`。フックに登録すると、編集のたびに実行する | `yomiyasu_lint.py`。フックは設定したときだけ動く | `tsuzuri.py`。閲覧アプリと共有ファイル (`.tsz`) がある |
| 対応するエージェント | Claude Code | Claude Code、Codex、Cursor など | Claude Code、Codex、Antigravity など |
| ライセンス | Apache-2.0 | MIT | MIT |

<!-- jp-lint-enable -->

### 違いの要点

- 表記: yomiyasu は、表記の揺れを原文のままにします。対象は外来語の長音、送り仮名、全角と半角などです。このスキルは、これらを基準のドキュメントに合わせて直します。画面や公式の資料と表記をそろえたい製品ドキュメントや手順書に向いています。
- 直訳語: yomiyasu とこのスキルは、どちらも「枝」のような直訳語を直します。yomiyasu は直訳語を型で判定し、このスキルは語ごとの表とチェックスクリプトで調べます。
- 書き方の単位: tsuzuri は、文ごとに執筆意図と文機能を記録し、文書の隣に保存します。このスキルと yomiyasu は、書き上がった文書や、資料から書いた文書を直します。tsuzuri の README には、書き終えた文章を yomiyasu に通して言い回しを推敲すると書かれています。

### 使い分け

| 書くもの、直したいもの | 使うスキル |
| :--- | :--- |
| README、手順書、仕様書、UI 文言の用語と表記をそろえる | it-pro-writing-jp |
| AWS や Google Cloud の手順書を、各社のドキュメントの表記に合わせる | it-pro-writing-jp |
| AI が書いた技術記事や報告の、言い回しの不自然さを直す | yomiyasu |
| 提案書や記事を、文ごとの意図を記録しながら書く | tsuzuri |
| 人やほかの AI が書いた文章を、文の役割の観点でレビューする | tsuzuri |

同じ環境に入れる場合の設定は、「インストール」の 4 番目の手順を参照してください。

ほかにも、次のスキルが公開されています。説明は各リポジトリの概要の要約で、内容は確かめていません。

- [sumx21t-3310/document-writing](https://github.com/sumx21t-3310/document-writing): README、手順書、PR、報告書を、設計してから執筆します。
- [murasamelabo/japanese-writing-skills](https://github.com/murasamelabo/japanese-writing-skills): 日本語の文章を書く、直す、レビューするスキルです。技術文書用の tech-writing-ja があります。
- [coji/natural-japanese](https://github.com/coji/natural-japanese): 仕事の日本語を、読みやすく書いたり直したりするスキルです。
- [seigo2016/ja-writing-rules](https://github.com/seigo2016/ja-writing-rules): 読み手が一度で受け取れる日本語を書くための規約と、Claude 用のスキルです。

## 構成

```text
├── CLAUDE.md.snippet              # ~/.claude/CLAUDE.md に追記する内容 (任意)
├── settings.json.snippet          # チェックフックの設定 (任意)
├── it-pro-writing-jp/             # スキル本体
│   ├── SKILL.md                   # 優先順位、進め方、チェックの手順
│   ├── references/
│   │   ├── notation.md            # スペース、記号、長音、漢字とひらがな
│   │   ├── style-rules.md         # 文法、構成、敬語、仕様書
│   │   ├── ai-patterns.md         # AI に多い癖 (Claude 語) と判定の手順
│   │   ├── glossary.md            # IT 用語辞書
│   │   ├── ux-writing-guidelines.md   # UI 文言と操作手順
│   │   ├── extended-standards.md  # クラウド、API、アクセシビリティ、契約
│   │   └── cloud-vendors.md       # AWS と Google Cloud の文書の基準
│   └── scripts/
│       ├── jp_lint.py             # 日本語のチェック (手動とフックで共用)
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

3. ファイルの編集時に自動でチェックする場合は、`settings.json.snippet` の `PostToolUse` の項目を `~/.claude/settings.json` に追加します。既存のフックがある場合は、配列に要素を足します。macOS と Linux で `python` がない場合は、`python3` に変えます。

4. yomiyasu や tsuzuri と同じ環境に入れる場合は、`~/.claude/settings.json` に次の設定を加えます。yomiyasu と tsuzuri は名前を指定したときだけ使われ、技術文書にはこのスキルが使われます。

   ```json
   "skillOverrides": { "tsuzuri": "user-invocable-only", "yomiyasu": "user-invocable-only" }
   ```

5. AWS か Google Cloud の文書を扱うプロジェクトでは、プロジェクトの `.it-pro-writing-jp/base.txt` に `aws` か `gcp` と書きます。

以前のバージョンの `jp-lint-hook.sh` を登録している場合は、その設定を削除します。

## チェック

```bash
python it-pro-writing-jp/scripts/jp_lint.py README.md
python it-pro-writing-jp/scripts/jp_lint.py --spec 要件定義書.md
```

| レベル | 意味 | フックの動作 |
| :--- | :--- | :--- |
| `ERROR` | 文脈によらず直す表記 | 修正を求める |
| `WARN` | 文脈を見て判断する候補 | 参考情報として渡す |

- Markdown とテキストでは、用語、表記、文の長さをチェックします。コード、URL、引用は除きます。
- JSON、YAML、HTML、Vue、TSX、JSX、`.po`、`.strings` では、`ERROR` の語だけをチェックします。
- `Edit` の後は、変更した行だけをチェックします。文字を削除しただけの場合はチェックしません。
- フックは、`node_modules` と、プロジェクト内の `dist`、`build`、`vendor` にあるファイルをチェックしません。
- 対応する文字コードは UTF-8 だけです。手動のチェックでは、`ERROR` があれば終了コード 1、読み取れないファイルがあれば 2 を返します。
- 直さない語は、プロジェクトの `.it-pro-writing-jp/allow.txt` に 1 行に 1つずつ書きます。プロジェクトの用語集 (`glossary.md`) はチェックに反映されないので、チェックで指摘される語を採用した場合はこちらにも書きます。
- AWS か Google Cloud の表記で調べるには、`--base aws` か `--base gcp` を付けます。プロジェクトの `.it-pro-writing-jp/base.txt` に `aws` か `gcp` と書くと、フックもその基準で調べます。
- 文書の一部を除くには、`<!-- jp-lint-disable -->` と `<!-- jp-lint-enable -->` で囲みます。
- 環境変数 `JP_LINT_TEXTLINT=1` を設定すると、プロジェクトにある textlint もフックから実行します。プロジェクト内のプログラムが動くため、信頼できるリポジトリだけで使ってください。

## AI に多い癖 (Claude 語)

Claude などの LLM が書く日本語には、文法が正しくても不自然に読める癖があります。主な癖は次のとおりです。

- 英語の直訳
- 物を主語にした擬人化
- 中身のない前置きと締め
- チャットの応答の名残
- 誇張と抽象語

`references/ai-patterns.md` に癖の要点と例、判定の手順をまとめ、チェックスクリプトでも主な語と書式を `WARN` として調べます。

チェックスクリプトが調べるのは語と書式だけです。翻訳調の構文や段落の組み立ては、スキルが `ai-patterns.md` の判定の手順で確かめます。

<!-- jp-lint-disable -->
英語の IT 用語に辞書の訳語を当てた語 (「枝」「版」「保管庫」など) のうち主なものは、`references/glossary.md` の 3 節にまとめています。語ごとに推奨する語と、一般語として正しい使い方 (「命名規則」「秘密鍵」「第 2 版」など) を示しています。チェックスクリプトは、IT の文脈と分かる組み合わせ (「版管理」「Docker の画像」など) だけを `WARN` として調べます。
<!-- jp-lint-enable -->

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
