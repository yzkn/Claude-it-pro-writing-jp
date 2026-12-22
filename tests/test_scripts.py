"""python -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "it-pro-writing-jp" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import extract_glossary as eg  # noqa: E402
import jp_diff  # noqa: E402
import jp_lint  # noqa: E402


def levels(text, suffix=".md", **kw):
    return {i[2] for i in jp_lint.lint(text, suffix, **kw)}


class Lint(unittest.TestCase):
    def test_正しい文とコードは指摘しない(self):
        for text in [
            "お知らせを掲載します。", "目視で確かめる。", "内容を確かめ、送信する。", "新規事業の立ち上げを支援した。",
            "結果をメールで知らせる。", "表記をそろえる。", "A、B、C、D、E を使う。", "設定を保存します。", "Usage:\n", "対象を 1つ選びます。",
            "次の手順で実行します。\n\n```yaml\nkey:\n```\n", "```python\ndef f():\n    # 漏洩\n```\n",
            "> 原文ママ「情報漏洩」\n", "`漏洩` という語を検索します。", "[保存] をクリックします。",
            "変更を保存しますか?", "詳細は [手順](https://example.com/漏洩) を参照してください。",
            "---\ndescription: 漏洩（テスト）\n---\n本文です。", "Python 3.14 を使います。",
            "エラーがないとは限りません。", "この欄は空でない必要があります。",
            "例を示します。\n\n    print('漏洩')\n\n    # 改竄\n", "- 項目\n\n      漏洩\n", "[a]: ./漏洩.md\n", "[a]: <漏洩 b.md> \"題\"\n",
            "- > 漏洩\n", "1. > 漏洩\n", "お金を下さい。", "出来事と出来高を記録する。",
            "ユーザビリティを高める。", "フィルタリングとモニタリングを行う。", "コンテナーを使う。",
        ]:
            with self.subTest(text):
                self.assertEqual(levels(text), set())

    def test_リソースとコードは語だけを見る(self):
        self.assertEqual(levels("services:\n  web:\n", ".yaml"), set())
        self.assertEqual(levels("<script>\n case 1:\n</script>（例）", ".vue"), set())
        for s in (".html", ".po", ".strings", ".json"):
            self.assertEqual(levels('"情報漏洩"', s), {"E"})

    def test_ERROR(self):
        for text in ["情報漏洩が起きた。", "改竄を防ぐ。", "データを復号化する。", "レポジトリを作る。",
                     "保存して下さい。", "利用出来ます。", "ご確認下さい。", "お待ち下さい。", "お問い合わせ下さい。", "お知らせ下さい。",
                     "利用出来なかった。", "利用出来ず、", "利用出来れば", "利用出来て",
                     "- 項目\n\n    漏洩の続き\n", "1. 項目\n   - 子\n\n     漏洩\n", "本文\n    漏洩\n", "[^1]: 注\n\n    漏洩\n",
                     "- 項目\n\n  ```\n  a\n  ```\n\n    漏洩\n"]:
            with self.subTest(text):
                self.assertIn("E", levels(text))

    def test_WARN(self):
        for text in [
            "サーバーを立ち上げる。", "ログの確かめを行う。", "セキュリティの弱点がある。", "フォルダを開く。",
            "メモリーが不足する。", "手順は次のとおりです: \n", "手順は次のとおりです：\r\n", "結論から言うと、速度です。",
            "画期的な機能です。", "保守性担保機能形骸化防止策です。", "あ" * 101 + "。", "朝に起きて、顔を洗って、服を着て、駅に行き、働く。",
            "使えないわけではない。", "削除することができます。", "削除してもよろしいですか?", "PythonでAPIを使う。",
            "設定（任意）です。", "アクセス トークンを使う。", "アクセス・トークンを使う。", "第3章です。",
            "コンテナを使う。", "フィルタを使う。", "プロバイダを選ぶ。", "サーバレスを使う。",
        ]:
            with self.subTest(text):
                self.assertEqual(levels(text), {"W"})

    def test_Claude語(self):
        for text in [
            "おっしゃるとおりです。", "参考になれば幸いです。", "ここで大事なのは、順序です。",
            "エラーが静かに失敗する。", "開かれた問いである。", "この機能は一括削除を可能にします。",
            "ログが真実を語る。", "設計の羅針盤です。", "一概には言えませんが、速いです。",
            "速さ — それが利点です。", "完了しました ✅", "A／B を選ぶ。", "その主張に他なりません。",
            "- **速度**: 速い\n- **容量**: 大きい\n- **価格**: 安い\n",
            "速度が上がる。また、容量が増える。さらに、価格が下がる。",
        ]:
            with self.subTest(text):
                self.assertEqual(levels(text), {"W"})

    def test_直訳しやすい語(self):
        for text in [
            "版管理を始める。", "別窓で開く。", "コミットの戻しを行う。", "作業の枝を切る。", "DB の表を結合する。",
            "コードの保管庫を作る。", "ファイルの置き場を決める。", "索引を張る。", "書庫を読み込む。", "道具を入れる。",
            "台本を実行する。", "一時ファイルを掃除する。", "ファイアウォールの規則を足す。", "型検査を通す。",
            "利用場面を挙げる。", "偽のサーバーを使う。", "API の窓口を作る。", "札を付ける。", "秘密値を渡す。",
            "API 鍵を発行する。", "主鍵を張る。", "埋め込みモデルを使う。", "埋め込みシステムを作る。",
            "私有リポジトリに置く。", "コードを組み立てる。", "組立手順です。",
            "Docker の画像を取得する。", "デプロイを打つ。", "本番環境に配置する。", "main の木に戻る。",
            "作業木を作る。", "if の枝を通る。", "コンテキスト窓が埋まる。", "登録表に載せる。",
        ]:
            with self.subTest(text):
                self.assertEqual(levels(text), {"W"})

    def test_直訳しやすい語の正しい使い方は指摘しない(self):
        for text in [
            "第 2 版を刊行した。", "日本語版を使う。", "窓口に問い合わせる。", "設定を元に戻します。",
            "変更を切り戻しする。", "申請を差し戻しにする。", "枝刈りで探索を減らす。", "次の表に示す。",
            "命名規則に従う。", "秘密鍵を保管する。", "公開鍵を登録する。", "名札を付ける。", "成果物を検査する。",
            "動画を埋め込みます。", "私有地に入らない。", "家具を組み立てる。", "巻末の索引を見る。",
            "行と列を入れ替える。", "そういう場面がある。", "偽サイトに注意する。",
            "画像を圧縮する。", "ボタンを右に配置する。", "木構造で表す。", "プルリクエストを提出する。",
        ]:
            with self.subTest(text):
                self.assertEqual(levels(text), set())

    def test_基準ごとの表記(self):
        cases = {
            # 文: (microsoft, aws, gcp) で WARN が出るか
            "コンテナを起動する。": (True, False, False),
            "コンテナーを起動する。": (False, True, True),
            "パラメータを渡す。": (True, False, False),
            "クラスターを作る。": (False, False, True),
            "インターフェースを使う。": (False, True, False),
            "インターフェイスを使う。": (False, False, True),
            "既定値を使う。": (False, True, True),
            "サーバを起動する。": (True, True, True),
            "サービス アカウントを作る。": (True, True, False),
            "サイズ（GiB）を指定する。": (True, True, False),
        }
        for text, expected in cases.items():
            for base, warn in zip(jp_lint.BASES, expected):
                with self.subTest(text=text, base=base):
                    self.assertEqual(levels(text, base=base), {"W"} if warn else set())

    def test_基準はプロジェクトのファイルから読む(self):
        with tempfile.TemporaryDirectory() as d:
            doc = Path(d) / "a.md"
            doc.write_text("x", encoding="utf-8")
            self.assertEqual(jp_lint.load_base(doc), "microsoft")
            (Path(d) / ".it-pro-writing-jp").mkdir()
            (Path(d) / ".it-pro-writing-jp" / "base.txt").write_text("# 基準\naws\n", encoding="utf-8")
            self.assertEqual(jp_lint.load_base(doc), "aws")
            (Path(d) / ".it-pro-writing-jp" / "base.txt").write_text("azure\n", encoding="utf-8")
            self.assertEqual(jp_lint.load_base(doc), "microsoft")

    def test_Claude語に似た正しい文は指摘しない(self):
        for text in [
            "データが壊れた場合は、復元します。", "利用可能にします。", "なお、設定は保存されます。",
            "- **注意**: 元に戻せません。\n- 次に進みます。\n",
            "- **速度**: 速い\n- **容量**: 大きい\n",
            "速度が上がる。また、容量が増える。\n\nさらに、価格が下がる。",
            "```text\n├── a\n──── b\n```\n", "オン/オフを切り替えます。",
            "Fast — and small. ✅\n", "- **Speed**: fast\n- **Size**: small\n- **Cost**: low\n",
        ]:
            with self.subTest(text):
                self.assertEqual(levels(text), set())

    def test_仕様書の曖昧語は指定時だけ(self):
        self.assertEqual(levels("適宜、再起動すること。"), set())
        self.assertEqual(levels("適宜、再起動すること。", spec=True), {"W"})

    def test_チェックの除外(self):
        self.assertEqual(levels("<!-- jp-lint-disable -->\n漏洩\n<!-- jp-lint-enable -->\n"), set())
        self.assertEqual(levels("<!-- jp-lint-disable -->\n漏洩\n<!-- jp-lint-enable -->\n漏洩"), {"E"})
        self.assertEqual(levels("`<!-- jp-lint-disable -->` を使います。\n\n漏洩"), {"E"})
        self.assertEqual(levels("```\n<!-- jp-lint-disable -->\n```\n\n漏洩"), {"E"})
        self.assertEqual(levels("<!-- jp-lint-disable -->\n```\na\n```\n漏洩\n<!-- jp-lint-enable -->\n"), set())
        self.assertEqual(levels("字下げは .txt ではコードではない。\n\n    漏洩", ".txt"), {"E"})
        self.assertEqual(levels("漏洩対策センターです。", allow=["漏洩対策センター"]), set())

    def test_行番号(self):
        self.assertEqual(jp_lint.lint("```\na\n```\n\n情報漏洩。", ".md")[0][:2], (5, 3))


class Hook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def run_hook(self, name, text, env=None, **tool_input):
        path = self.dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
        event = {"tool_input": {"file_path": str(path), **tool_input}}
        r = subprocess.run([sys.executable, str(SCRIPTS / "jp_lint.py"), "--hook"], capture_output=True,
                           input=json.dumps(event, ensure_ascii=False).encode("utf-8"), env={**os.environ, **(env or {})})
        return r.returncode, r.stdout.decode("utf-8"), r.stderr.decode("utf-8")

    def test_終了コードと出力(self):
        self.assertEqual(self.run_hook("a.md", "設定を保存します。"), (0, "", ""))
        code, out, err = self.run_hook("b.md", "漏洩 C:\\new\\table")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("漏えい", err)
        code, out, err = self.run_hook("c.md", "フォルダを開く。")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("フォルダ", json.loads(out)["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(self.run_hook("d.py", "# 漏洩"), (0, "", ""))

    def test_Editは変更した行だけを見る(self):
        text = "情報漏洩。\r\n\r\n設定を\r\n保存します。\r\n"
        self.assertEqual(self.run_hook("a.md", text, new_string="設定を\n保存します。")[0], 0)
        self.assertEqual(self.run_hook("a.md", text, new_string="情報漏洩。")[0], 2)
        self.assertEqual(self.run_hook("a.md", text, new_string=""), (0, "", ""))
        self.assertEqual(self.run_hook("a.md", text)[0], 2)

    def test_除外フォルダーはプロジェクトの中だけで判定する(self):
        root = {"CLAUDE_PROJECT_DIR": str(self.dir / "build" / "app")}
        self.assertEqual(self.run_hook("build/app/a.md", "漏洩", env=root)[0], 2)
        self.assertEqual(self.run_hook("build/app/dist/a.md", "漏洩", env=root)[0], 0)
        self.assertEqual(self.run_hook("build/app/node_modules/x/a.md", "漏洩", env=root)[0], 0)

    def test_読み取れない入力(self):
        code, out, err = self.run_hook("a.md", "漏洩".encode("cp932"))
        self.assertEqual((code, err), (0, ""))
        self.assertIn("UTF-8", json.loads(out)["hookSpecificOutput"]["additionalContext"])
        (self.dir / "ok.md").write_text("漏洩", encoding="utf-8")
        run = [sys.executable, str(SCRIPTS / "jp_lint.py")]
        r = subprocess.run(run + [str(self.dir / n) for n in ("a.md", "none.md", "ok.md")], capture_output=True)
        self.assertEqual(r.returncode, 2)
        self.assertNotIn(b"Traceback", r.stderr)
        self.assertIn("ERROR 1 件", r.stdout.decode("utf-8"))
        r = subprocess.run(run + ["--hook"], input=b"", capture_output=True)
        self.assertEqual(r.returncode, 1)
        self.assertNotIn(b"Traceback", r.stderr)

    def test_許可リスト(self):
        (self.dir / ".it-pro-writing-jp").mkdir()
        (self.dir / ".it-pro-writing-jp" / "allow.txt").write_text("# 固有名詞\n漏洩対策センター\n", encoding="utf-8")
        self.assertEqual(self.run_hook("a.md", "漏洩対策センターです。")[0], 0)

    def test_textlintは終了コードで判定する(self):
        bin_dir = self.dir / "node_modules" / ".bin"
        bin_dir.mkdir(parents=True)
        if os.name == "nt":
            (bin_dir / "textlint.cmd").write_text("@echo 10 problems\n@exit /b 1\n")
        else:
            f = bin_dir / "textlint"
            f.write_text("#!/bin/sh\necho 10 problems\nexit 1\n")
            f.chmod(0o755)
        code, _, err = self.run_hook("a.md", "設定を保存します。", env={"JP_LINT_TEXTLINT": "1"})
        self.assertEqual(code, 2)
        self.assertIn("10 problems", err)
        self.assertEqual(self.run_hook("a.md", "設定を保存します。", env={"JP_LINT_TEXTLINT": "0"})[0], 0)


class Extract(unittest.TestCase):
    def test_json(self):
        self.assertEqual(eg.ui_terms(eg.from_json('{"a":"保存","b":["削除","Save"],"c":"https://x.jp"}')), ["保存", "削除"])

    def test_po(self):
        text = ('msgid ""\nmsgstr ""\n"Content-Type: x\\n"\n\nmsgid "l"\nmsgstr ""\n"保存し"\n"ます"\n\n'
                'msgid "d"\nmsgid_plural "x"\nmsgstr[0] "複数件"\n\n#, fuzzy\nmsgid "a"\nmsgstr "あいまい"\n\n'
                '#~ msgid "b"\n#~ msgstr "廃止"\n')
        self.assertEqual(eg.ui_terms(eg.from_po(text)), ["保存します", "複数件"])

    def test_strings(self):
        text = '/* "x" = "無効"; */\n"a" = "\\"保存\\"を押す"; // c\n  "c" = "削除";\n"u" = "http://x 共有";\n'
        self.assertEqual(eg.from_strings(text), ['"保存"を押す', "削除", "http://x 共有"])

    def test_文字コード(self):
        with tempfile.TemporaryDirectory() as d:
            for enc in ("utf-8", "utf-8-sig", "utf-16"):
                p = Path(d) / "a.strings"
                p.write_text('"a" = "保存";', encoding=enc)
                self.assertEqual(eg.from_strings(eg.read_text(p)), ["保存"])


class Diff(unittest.TestCase):
    def changes(self, before, after):
        lost, gained = set(), set()
        for *_, a, b in jp_diff.compare(before, after):
            lost |= set(+a)
            gained |= set(+b)
        return lost, gained

    def test_意味を変えない推敲は指摘しない(self):
        for before, after in [
            ("設定することができます。", "設定できます。"),
            ("Pythonで3回実行して下さい。", "`Python` で 3 回実行してください。"),
            ("サーバを立ち上げる。", "サーバーを起動する。"),
            ("再起動しなければならない。", "再起動すること。"),
            ("ログを全て確かめる。", "ログをすべて確認する。"),
            ("２，０００件（例）です。", "2,000 件 (例) です。"),
            ("一つ選ぶ。", "1つ選ぶ。"),
            ("保守性担保機能の形骸化の防止", "保守性を保つ仕組みが形骸化するのを防ぐ"),
            ("設定を変更しなくてはならない。", "設定を変更する必要があります。"),
            ("エラーがない場合は終了する。", "エラーがなければ終了する。"),
            ("確認せずに実行する。", "確認しないで実行する。"),
            ("ログインしないでください。", "ログインしないこと。"),
            ("問題なく動く。", "正常に動作する。"),
            ("三回試す。", "3 回試す。"),
            ("ログは残る。設定も残る。", "ログは残る。\n\n設定も残る。"),
        ]:
            with self.subTest(before):
                self.assertEqual(self.changes(before, after), (set(), set()))

    def test_意味が変わる推敲を見つける(self):
        for before, after, lost, gained in [
            ("失敗する場合がある。", "失敗する。", {"推量"}, set()),
            ("再起動してもよい。", "再起動すること。", {"許可"}, {"義務"}),
            ("エラーを検出できる。", "エラーを検出する。", {"可能"}, set()),
            ("削除できません。", "削除できます。", {"不可能"}, {"可能"}),
            ("管理者だけが使う。", "管理者が使う。", {"限定 (だけ、のみ)"}, set()),
            ("約 100 件ある。", "100 件ある。", {"概数 (約、程度)"}, set()),
            ("30 日保存する。", "90 日保存する。", {"数値 30"}, {"数値 90"}),
            ("10 件以上を送る。", "10 件を超えると送る。", {"以上"}, {"超える"}),
            ("ログは消えない。", "ログは消える。", {"否定"}, set()),
            ("再起動することが望ましい。", "再起動すること。", {"推奨"}, {"義務"}),
            ("`max_size` を使う。", "`maxSize` を使う。", {"英字 max_size"}, {"英字 maxSize"}),
            ("毎日実行する。", "実行する。", {"頻度"}, set()),
            ("一部のログを消す。", "ログを消す。", {"一部 (主に、多く)"}, set()),
            ("停止する予定だ。", "停止する。", {"予定"}, set()),
            ("原因は不明だ。", "原因はメモリ不足だ。", {"不明 (未定、調査中)"}, set()),
            ("4月1日まで使える。", "4月1日から使える。", {"終点 (まで)"}, {"起点 (から)"}),
            ("おそらく設定の誤りだ。", "設定の誤りだ。", {"推量"}, set()),
            ("成功したようだ。", "成功した。", {"推量"}, set()),
            ("最大10件を返す。", "10件を返す。", {"上限・下限"}, set()),
            ("起動しないことがある。", "起動しない。", {"推量"}, set()),
            ("障害は復旧したとのことだ。", "障害は復旧した。", {"伝聞"}, set()),
        ]:
            with self.subTest(before):
                self.assertEqual(self.changes(before, after), (lost, gained))

    def test_離れた箇所の増減を打ち消さない(self):
        before = "失敗する場合がある。\n\n変わらない文です。\n\n成功する。"
        after = "失敗する。\n\n変わらない文です。\n\n成功する場合がある。"
        self.assertEqual(len(jp_diff.compare(before, after)), 2)

    def test_コードブロックの変更(self):
        self.assertEqual(len(jp_diff.compare("```\na=1\n```\n", "```\na=2\n```\n")), 1)
        self.assertEqual(jp_diff.compare("```\na=1\n```\n", "```\na=1\n```\n"), [])

    def test_GitのHEADと比べる(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "文書.md"
            path.write_text("失敗する場合がある。\n", encoding="utf-8")
            git = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
            for cmd in (["init", "-q"], ["add", "."], ["commit", "-qm", "t"]):
                subprocess.run(git + cmd, cwd=d, check=True, capture_output=True)
            path.write_text("失敗する。\n", encoding="utf-8")
            run = [sys.executable, str(SCRIPTS / "jp_diff.py")]
            r = subprocess.run(run + [str(path)], capture_output=True)
            self.assertEqual(r.returncode, 0)
            self.assertIn("減った語: 推量", r.stdout.decode("utf-8"))
            new = Path(d) / "new.md"
            new.write_text("x", encoding="utf-8")
            self.assertEqual(subprocess.run(run + [str(new)], capture_output=True).returncode, 2)


class Bundle(unittest.TestCase):
    def test_スキルの文書にERRORが無い(self):
        for p in [ROOT / "README.md", *sorted((ROOT / "it-pro-writing-jp").rglob("*.md"))]:
            items = jp_lint.lint(p.read_text(encoding="utf-8"), ".md")
            self.assertEqual([jp_lint.show(i) for i in items if i[2] == "E"], [], p.name)

    def test_SKILLが参照するファイルがある(self):
        import re
        text = (ROOT / "it-pro-writing-jp" / "SKILL.md").read_text(encoding="utf-8")
        for ref in set(re.findall(r"(?:references|scripts)/[\w.-]+", text)):
            self.assertTrue((ROOT / "it-pro-writing-jp" / ref).is_file(), ref)


if __name__ == "__main__":
    unittest.main()
