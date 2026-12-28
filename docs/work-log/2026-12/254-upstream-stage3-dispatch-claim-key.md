# 上流対応 段階3: 試行レビューの dispatch claim のキー

- Issue: [#254](https://github.com/rectaris/temp_project/issues/254)
- プルリクエスト: [#260](https://github.com/rectaris/temp_project/pull/260)
- 完了日: 2026-12-28
- 結果: 実装が完了（プルリクエストのマージ待ち）
- 記録の種別: 通常

## 決めたこと

- 進め方は、所有者の決定（2026-12-27、取り込みを止めて上流で直して出し直す）と、Issue #254 の段階の計画に従う。
  この記録は、段階3（指摘2）の実施記録である。
- claim のキーは、実行・承認・試行回・候補の同一性から作る。
  レビューアーのセッションは、claim の中身（packet の要約値）にだけ残す。
- 既存の記録（管理記録、試行の記録ファイル、claim の記録ファイル）の形式は変えない。
  変わるのは、新しく書かれる claim のファイル名の決め方だけである。

## 変更の概要

- `scripts/project_workflow/native_review_execution.py` を変更した（テンプレート側の対応ファイル `template/.project-agent-workflow/scripts/native_review_execution.py` へも同じ変更を入れた）。
  - 試行の dispatch claim のキーを、packet 全体の要約値から、packet が結び付ける実行・承認・試行回・候補の同一性の要約値へ変えた。
    従来は、dispatch のたびに新しいレビューアーのセッションが作られ、そのセッションの要約値が packet に入るため、packet の要約値が変わり、claim のキーが別のファイルを選んでいた。
    未解決の dispatch が残っていても、同じ候補への2回目のモデル実行が通ってしまう状態だった。
    変更後は、同じ候補への2回目の dispatch は、残っている claim に当たって拒否される。
    通常のレビューが予約キーで得ている1回限りと中断時の保護が、試行でも効くようになる。
  - セッションの要約値は、claim の中身が持つ packet の要約値に残る。
    collect 側の確認（claim の中身と、保存された記録の一致）は従来どおりである。
- 仕様（`docs/agent/SPEC_EXECUTION_STATE.md` と、テンプレート側の対応する仕様 `template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md`）へ、claim のキーは実行・承認・試行回・候補の同一性だけで作り、dispatch 自身が作ったセッションでは作らないことを書き足した。
- テストを足した。
  - `test_trial_dispatch_claim_ignores_the_fresh_reviewer_session`: セッションが違う2回目の dispatch（packet の要約値は違う）が、同じ claim に当たって拒否され、claim の中身が変わらないこと。
    候補が違えば、別の claim として通ること。
    claim の中身に同一性の要約値が入り、packet の要約値がセッションを含む形で残ることも確かめる。
  - あわせて、テスト配分表（`tests/validation-tools-assignment.json`）へ1件を登録した。

## 検証の結果

- 追加したテスト1件は合格した（生成元とテンプレート側の両方のモジュールで確認した）。
- 変更した経路に触れる既存のテスト4件（予約キーの2重 dispatch の拒否、経路確認の2重 dispatch の拒否、試行の dispatch と collect の通し、試行の packet の到達）は合格した。
- テンプレートのそろい方の検査は合格した。
  テスト配分表の照合（`tests/validation-tools-shard.py --check-only`）は合格した。
- 生成元とテンプレート側のファイルが一致し、変更内容も同じであることを確かめた。
- 全体の合否は、このプルリクエストの CI で確定する。

## 残り

- Issue #254 の段階4（指摘1）と段階5（指摘6）は、別のプルリクエストで続ける。
- 6件すべてがそろった後に、新しい公開（v1.13.1 が候補）を行う。
