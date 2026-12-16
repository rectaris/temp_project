# OpenCode Go transport へ egress proxy 対応を足す（Issue #48、段階1.5-A 実装）

- Issue: [#48](https://github.com/rectaris/temp_project/issues/48)
- プルリクエスト: [#159](https://github.com/rectaris/temp_project/pull/159)
- 完了日: 2026-12-16
- 結果: 完了（この段階の範囲）
- 記録の種別: 通常

## 決めたこと

- 設計は `DESIGN-proxy.md`（Issue #48 の作業記録側）に従い、Codex 相談（基本階層・最新 Sol・effort high、2026-12-16）の「修正して推奨」に沿って実装した。
  相談の指摘のうち、環境由来 proxy の許可リスト固定とテスト CA による TLS 統合テストは採用しなかった。
  理由は設計文書の8節に記録したとおりで、このリポジトリが他環境へ配布されるテンプレートであることと、証明書検証の差し替え口を作らないためである。
- proxy 設定は宛先を持たない形にした。
  CONNECT の宛先は常に relay の固定した `UpstreamTarget` から取るため、proxy の利用が汎用プロキシ化にはならない。

## 変更の概要

- `scripts/project_workflow/opencode_go_transport.py`（とバイト同一の template 側コピー）に、proxy 設定の解決・検証と、接続確立の CONNECT トンネル化を足した。
  解決は `create_transport` の時点で1回だけ行い、環境変数 `https_proxy`、無ければ `HTTPS_PROXY` を、宛先が既定の固定ターゲットのときにだけ読む。
  読めない値は fail-closed で開始を拒み、直接接続へは落ちない。
  proxy の利用者情報は既存の `_Secret` で包み、CONNECT のヘッダとして親 relay だけが送る。
- `tests/opencode_go_transport.py` に `ProxyConnectionTests`（9件）を追加した。
  偽 proxy とダミー値だけで、CONNECT の宛先・認可の分離・fail-closed・拒否応答・停滞・認可と上限が接続より前にあることを確かめる。
- `docs/agent/SPEC_EXTERNAL_SERVICES.md` と template 側の対応コピーに、親 relay が環境の egress proxy を CONNECT で使えることと、その条件を追記した。
- backend・execution・CLI・実験定義・構成ファイルは変更していない。

## 検証結果

- 行った検証（コマンド）:
  - `python3 -m unittest tests.opencode_go_transport.ProxyConnectionTests`（9件）
  - `python3 -m unittest tests.opencode_go_transport`（60件。対象ファイル全体）
  - `python3 scripts/check-copier-template.py`（両コピーのバイト同一を含む静的チェック）
  - `python3 -m py_compile`（transport の両コピー）と `git diff --check`
- 結果: 追加した9件は全て合格した。
  対象ファイル全体では60件中59件が合格し、残る1件（Bubblewrap の隔離テスト）は `bwrap: Can't mount proc on /newroot/proc: Operation not permitted` で失敗した。
  この失敗は変更前のベースラインでも同じテストが同じ署名で失敗することを確かめたため、この VM の環境要因であり、今回の変更によるものではない。
  静的チェックは合格した（実行前に、新規クローンのファイルモードを git の記録どおり 755 へそろえる必要があった。内容の変更ではない）。
- CI: フルスイートはプルリクエストの CI に委任している。
- 行っていない検証と、その理由: ローカルでのフルスイート実行と、実験の実実行は行っていない。
  対象を絞った検証をローカルで行い全体は CI で確認する進め方のためであり、実験の実実行は Issue #48 の次の段階の範囲である。
  TLS と CONNECT の実疎通は、設計段階で実 proxy を使って実測済みであり（認証あり 200／認証なし 401）、段階2の開始前にも再確認する。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: OpenCode Go transport の接続確立だけ。
  proxy が無い環境では従来どおり直接接続し、上流へ送る要求そのものは変わらない。
- 戻す方法: マージ前であれば、このプルリクエストを閉じることで取り下げられる。
  マージ後に問題が見つかった場合は、修正のプルリクエストで変更を戻す。

## レビュー指摘への対応（2026-12-16、PR #159）

- Codex レビューの指摘（CONNECT ハンドシェイクを relay の shutdown で止められるようにすること）は、実物で裏付けが取れたため妥当として対応した。
  応答ヘッダを少しずつ流し続ける偽 proxy で再現したところ、修正前は試行の deadline が0.5秒でも `close()` が proxy の切断（2.5秒）まで止まった。
  原因は、接続の登録が `connect()` の完了後だったことと、ソケット timeout が個別の読み取りしか制限しないことの2つである。
- 修正は transport の両コピーに同じ内容を入れた。
  接続を dial の前に登録し、確立が deadline を超えたらソケットを shutdown する見張りを足し、socket timeout は残り時間そのものを使い、確立の途中で終了が確定した接続は資格情報を持って進まないようにした。
  手書き CONNECT への切り替えはしていない。
- 検証: 偽 proxy の trickle 応答を使う回帰テストを1件追加した。
  修正後は同じ再現で、deadline ちょうど（0.5秒）に試行が `deadline_exceeded` で終わり、`close()` は待たされない。
  対象テストは61件中60件が合格し、残る1件は変更前から同じ署名で失敗する Bubblewrap の環境要因である。
  `scripts/check-copier-template.py`（両コピーのバイト同一を含む）は合格した。

## 残件

- Issue #48 の第1回測定（段階2）は未実施。
  このプルリクエストのマージ後に、開始前の実環境確認を含めて行う。
