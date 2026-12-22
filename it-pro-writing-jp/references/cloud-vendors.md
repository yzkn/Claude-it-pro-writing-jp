# クラウドベンダー別の基準

このスキルの基準は、Microsoft の日本語スタイルガイドと Microsoft Learn の日本語版である。AWS や Google Cloud について書く文書では、そのベンダーの日本語ドキュメントを基準にする。読者が画面やドキュメントで見る表記と、本文の表記をそろえるためである。

## 1. 基準を決める

文書の主題で、次のように決める。

| 文書の主題 | 基準 | 参照する資料 |
| :--- | :--- | :--- |
| AWS のサービス | AWS | [AWS ドキュメントの日本語版](https://docs.aws.amazon.com/ja_jp/) |
| Google Cloud のサービス | Google Cloud | [Google Cloud ドキュメントの日本語版](https://cloud.google.com/docs?hl=ja) |
| Azure、Microsoft 製品、特定のベンダーに依存しない内容 | Microsoft (既定) | [Microsoft Learn の日本語版](https://learn.microsoft.com/ja-jp/) |

- 依頼者の指定、プロジェクトの用語集、既存の文書の表記が、この節より優先する (SKILL.md の 1 節)。
- 複数のクラウドを比べる文書では、依頼者に基準を確かめる。決まらなければ、主に扱うクラウドの基準にする。それも決まらなければ Microsoft にする。
- どの基準でも、各社のサービス名、機能名、画面の文字は、その会社の表記のまま書く。例: AWS の「アベイラビリティーゾーン」と Azure の「可用性ゾーン」を、同じ語にそろえない。
- プロジェクトの基準を固定するときは、`.it-pro-writing-jp/base.txt` に `aws` か `gcp` を書く。チェックスクリプトも、この基準で調べる。

基準を変えても、次の規則は変わらない。

- 意味の保持と、資料にない情報を足さない規則 (SKILL.md の 2 節)
- 文の組み立て (`style-rules.md`) と、AI に多い癖 (`ai-patterns.md`)
- 直訳しやすい語 (`glossary.md` の 3 節)
- 全角文字と半角文字の間の半角スペース。3 社とも入れている。

## 2. 基準ごとに変わる表記

次の表は、2026 年 12 月に各社の日本語ドキュメントで確かめた表記である。同じ会社でも、ページによって表記が揺れることがある。表にない語は、基準の資料で検索し、多く使われている表記に合わせる。

<!-- jp-lint-disable -->

| 項目 | Microsoft (既定) | AWS | Google Cloud |
| :--- | :--- | :--- | :--- |
| 長音 (`-er`、`-or`、`-ar`) | 付ける (`notation.md` の 3 節)。例: コンテナー、パラメーター、フォルダー | 語によって違う。付ける: ユーザー、サーバー、クラスター、プロバイダー、フィルター。付けない: コンテナ、パラメータ、フォルダ、エディタ、バッファ、コンピュータ | ユーザー、サーバー以外は付けない。例: コンテナ、パラメータ、フォルダ、クラスタ、フィルタ、プロバイダ、コンピュータ |
| Interface | インターフェイス | インターフェイス | インターフェース |
| Default | 既定 (デフォルトも可) | デフォルト | デフォルト |
| カタカナ複合語 | 続けて書く (このスキル独自) | 続けて書く。例: キーペア、セキュリティグループ、インスタンスタイプ | 資料の表記に合わせる。区切る: サービス アカウント、ファイアウォール ルール、アラート ポリシー。続ける: マシンタイプ、ブートディスク、ログエントリ |
| 丸括弧 | 半角 | 半角。例: `(オプション)` | 全角。例: `（GiB）` |
| 画面項目 | `[保存]` | `[保存]`。AWS のドキュメントは太字も付ける (`**[インスタンスを起動]**`) | `[保存]` |
| 画面項目の操作 | クリックする、選択する (`ux-writing-guidelines.md`) | 選択します | クリックします |
| Metric | メトリック | メトリクス | 指標 |
| Quota | クォータ | クォータ | 割り当て |
| Throttling | 調整 | スロットリング | スロットリング (Throttle は「スロットル」) |
| Latency | レイテンシ | レイテンシー | レイテンシ |
| Availability Zone | 可用性ゾーン | アベイラビリティーゾーン | ゾーン |

<!-- jp-lint-enable -->

- Google Cloud の基準でも、カタカナ複合語を新しく作るときは区切らずに書く。資料にある語だけを、資料の表記に合わせる。
- AWS の太字は、Markdown の文書で読みやすくなる場合だけ付ける。付けるなら文書内で統一する。

## 3. チェックスクリプトの動作

`--base aws` か `--base gcp` を付けるか、`.it-pro-writing-jp/base.txt` に基準を書くと、チェックスクリプトの次の規則が変わる。

| 規則 | Microsoft (既定) | AWS | Google Cloud |
| :--- | :--- | :--- | :--- |
| 長音を付ける語 | `-er` などの語 | ユーザー、サーバー、プロバイダー | ユーザー、サーバー |
| 長音を付けない語 | (調べない) | 2 節の表で「付けない」語と、インターフェイス | 2 節の表で「付けない」語と、インターフェース |
| 「既定値」「既定の」 | 調べない | デフォルトにする | デフォルトにする |
| 全角の丸括弧 | 半角にする | 半角にする | 調べない |
| カタカナ複合語のスペース | 入れない | 入れない | 調べない |

## 出典

<!-- 資料の題名は原文のまま -->
<!-- jp-lint-disable -->

- [コンソールのインスタンス起動ウィザードを使用して EC2 インスタンスを起動する (AWS)](https://docs.aws.amazon.com/ja_jp/AWSEC2/latest/UserGuide/ec2-launch-instance-wizard.html)
- [信頼性の柱: AWS Well-Architected フレームワーク (AWS)](https://docs.aws.amazon.com/ja_jp/wellarchitected/latest/reliability-pillar/wellarchitected-reliability-pillar.pdf)
- [AWS 用語集: Amazon CloudSearch (AWS)](https://docs.aws.amazon.com/ja_jp/cloudsearch/latest/developerguide/glos-chap.html)
- [VPC ファイアウォール ルールを使用する (Google Cloud)](https://cloud.google.com/vpc/docs/using-firewalls?hl=ja)
- [Windows Server VM を作成して管理する (Google Cloud)](https://docs.cloud.google.com/compute/docs/instances/windows/creating-managing-windows-instances?hl=ja)
- [ログベースの指標の概要 (Google Cloud)](https://cloud.google.com/logging/docs/logs-based-metrics?hl=ja)
- [Cloud Monitoring の割り当てと上限 (Google Cloud)](https://docs.cloud.google.com/monitoring/quotas?hl=ja)
- [Google Cloud Armor のレート制限の概要 (Google Cloud)](https://docs.cloud.google.com/armor/docs/rate-limiting-overview?hl=ja)
- [カタカナ表記に長音を付けるか、3 大クラウドまとめ (Zenn)](https://zenn.dev/dannykitadani/articles/db575b33f114d6): 長音の表の一部。筆者が検索結果を見て調べたもので、網羅的な調査ではない。

<!-- jp-lint-enable -->
