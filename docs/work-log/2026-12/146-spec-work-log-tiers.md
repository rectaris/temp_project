# SPEC_WORK_LOG の tier 指示を Issue ベースへ書き直し（Issue #146）

- Issue: [#146](https://github.com/rectaris/temp_project/issues/146)
- プルリクエスト: [#150](https://github.com/rectaris/temp_project/pull/150)
- 完了日: 2026-12-16
- 結果: 完了
- 記録の種別: 通常

## 決めたこと

- 矛盾の解消は、配布先ごとに直すのではなく、根本原因であるテンプレート側で行う。
  理由は、この文面が全配布先へ同一に配られるためである（Issue #146 の振り分け決定どおり）。
- 対象は原則としてテンプレート版 `SPEC_WORK_LOG.md` の文面のみとしたが、ルート版の同節がバイト単位で同一であり、検証スクリプトが両者を共有ダイジェストで束ねているため、ルート版も同じ文面に揃え、検証スクリプトの固定文とダイジェストも更新した。
  テンプレート側だけでは検証が合格しないための、最小限の拡大である。
- この完了記録は、当初プルリクエストに含まれていなかった。
  Codex レビューの P1 指摘を受けて実物で裏付けを取り、指摘が正しいと判断して、このプルリクエストへ追加した。

## 変更の概要

- `template/.project-agent-workflow/docs/agent/SPEC_WORK_LOG.md` と `docs/agent/SPEC_WORK_LOG.md` の Implementation Tiers 節を、Issue ベースの進め方へ書き直した。
  tier の記録先を active plan から Issue へ移し、Tier 1 の short active plan と admission、Tier 2 の manifest と restructuring contract の新規作成を取りやめ、escalation は plan の更新ではなく Issue の更新とした。
  tier 分類そのものと Tier 0 の文面は保持した。
- `scripts/check-root-agent-policy.py` の escalation 固定文と共有ダイジェストを、新文面へ更新した。

## 検証結果

- 行った検証（コマンド）:
  - `git diff --check`
  - `python3 scripts/check-root-agent-policy.py`
  - `python3 scripts/check-copier-template.py`
  - `python3 scripts/check-text-hygiene.py`
  - 対象テスト2件（`tests.validation_tools.plan` の Tier 0 mirrored pair の受け入れと脱落検出）
- 結果: 上記のローカル検証は全て合格した。
- CI: フルスイートはプルリクエストの CI に委任している。
  先頭コミット `189c8f95` の CI は https://github.com/rectaris/temp_project/actions/runs/49701184192 ほかで実行された。
- 行っていない検証と、その理由: ローカルでのフルスイート実行は行っていない。
  対象を絞った検証をローカルで行い、全体はプルリクエストの CI で確認する進め方（pre-pr-verification）のためである。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: このファイルを配布される全プロジェクトの、エージェント向け指示文のみ。
  実行コードへの影響はない。
  この記録の追加自体は、文書だけの変更で影響はない。
- 戻す方法: マージ前であれば、このプルリクエストを閉じることで取り下げられる。
  マージ後に問題が見つかった場合は、修正のプルリクエストで文面を戻す。

## 残件

- 受け入れ条件「修正が将来のリリースに含まれ、配布先へ配られる」は、次回リリース時に満たされる。
  公開済みの v1.7.0 には含めていない。
