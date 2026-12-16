# SPEC_ORCHESTRATION.md の Stop Review Gate 節を現行の実物に合わせて直す（Issue #161）

- Issue: [#161](https://github.com/rectaris/temp_project/issues/161)
- プルリクエスト: [#165](https://github.com/rectaris/temp_project/pull/165)
- 完了日: 2026-12-16
- 結果: PR 作成まで完了（マージと Issue のクローズは段階4で行う）
- 記録の種別: 通常

## 決めたこと

- テンプレートの仕様文を現行の実物に合わせて直し、実物の挙動は変えない。
  no-op bridge をテンプレートへ取り込む方向は採らない。
  - 出典: [owner] ユーザーの決定（2026-12-16、gakumasu-timeline Issue #18 の作成元チャット）。
- root 版（`references/orchestration.md`）は変更しない。
  対応する節が無く、関連する1文も現行の実物と矛盾せず、`scripts/check-copier-template.py` の対応づけも当該節の一致を要求しないためである。
  - 出典: [assignee] 段階2の判定（checker と実物の照合に基づく）。[parent] 段階2の親確認で承認。
- この作業は Tier 1（light ではない）として扱う。
  配布される SPEC の中身自体が変わるため、先行例（Issue #108）と同じく light の条件を狭く読んで通したことにしない。
  Tier 記録は開始前に Issue #161 へ投稿した。
  - 出典: [parent] 段階3の指示（SPEC_WORK_LOG.md の Implementation Tiers と Issue #108 の先例に基づく）。
- このプルリクエストには自動クローズの参照（`Closes #161`）を入れない。
  クローズは、マージ後に受け入れ条件の充足を確認してから段階4で手動で行うためである。
  - 出典: [parent] 段階3の指示。

## 変更の概要

- `template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md` の Stop Review Gate 節の2行を、現行の実物に合わせて書き直した。
  - 253行目: Stop gate はターンの終了を決して止めず、lifecycle check の失敗は stderr への助言として出し、常に empty decision を返す、という内容に直した。
  - 257行目: legacy bridge は正規実装へ転送する形であり、追加の hook source として呼ばれても、正規実装が助言のみ・empty decision のため終了は止まらない、という内容に直した。
- 正規実装と bridge のコードは変更していない。

## 検証結果

- 行った検証（コマンド）:
  - `git diff --check`
  - `python3 scripts/check-text-hygiene.py`
  - `python3 scripts/check-copier-template.py`
  - `python3 -m unittest tests.hooks.gates.StopReviewGateTest`（bridge 転送テストを含む20件）
- 結果: 上記のローカル検証は全て合格した。
  - `check-copier-template.py` は、着手直後の clone では実行ファイルのファイルシステム上のモードが Git 索引（100755）と食い違う（全件 770）ために失敗したが、変更前の素の状態でも同一に失敗する clone 側の事象であることを確認した。
    索引どおりのモード（755）へそろえた後は合格した。
    この調整は Git の差分には現れない。
- 確認した版: 上記のローカル検証は、第1コミット `eb98b877` 時点の作業ツリーで実施した（この第2コミットは、記録へのプルリクエスト番号の追記と索引行の追加のみ。索引行は後のコンフリクト解消で Issue #167 案A に従い落とし、main の生成済み索引を正とした）。
- CI: フルスイートはプルリクエストの CI に委任している。
- 行っていない検証と、その理由: ローカルでのフルスイート実行は行っていない。
  対象を絞った検証をローカルで行い、全体はプルリクエストの CI で確認する進め方（pre-pr-verification）のためである。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: このファイルを配布される全プロジェクトの、エージェント向け指示文のみ。
  実行コードへの影響はない。
- 戻す方法: マージ前であれば、このプルリクエストを閉じることで取り下げられる。
  マージ後に問題が見つかった場合は、修正のプルリクエストで文面を戻す。

## 残件

- マージはユーザーが行う。
- マージ後の段階4: Issue #161 の完了コメントとクローズ、および gakumasu-timeline Issue #18 へ見直し条件が満たされたことを知らせるコメントの投稿。
- この修正が配布先へ配られるのは次回リリース時である。
