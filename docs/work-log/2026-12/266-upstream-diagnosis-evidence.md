# 上流対応: 診断の収集証拠から、出来事の証拠に含まれない2項目を分ける

- Issue: [#266](https://github.com/rectaris/temp_project/issues/266)
- プルリクエスト: [#269](https://github.com/rectaris/temp_project/pull/269)
- 完了日: 2026-12-28
- 結果: 実装が完了（プルリクエストのマージ待ち）
- 記録の種別: 通常

## 決めたこと

- 進め方は、所有者の決定（2026-12-28、Issue #266 と Issue #268 を上流で直して v1.13.2 で取り込み直す。Issue #267 は後続の公開へ回す）に従う。
  この記録は、Issue #266 の実施記録である。
- 直し方は、Issue に書かれた方向（収集用の付随情報は別に保存するか、イベント用証拠からこの2項目を除外する）のうち、付随情報を別に保存する形にした。
  段階4の判断（収集が確認した値をファイルに書き出し、親は残りの項目を足して記録する）は保たれる。
  変わるのは、出来事の証拠に含まれない2項目の置き場所だけである。

## 変更の概要

- `scripts/project_workflow/native_review_execution.py` を変更した（テンプレート側の対応ファイルへも同じ変更を入れた）。
  - 不具合の内容: 診断の収集が書く証拠ファイル（trial-diagnosis-evidence.json）に、出来事の証拠として許可されていない manifest_digest と finding_severities が含まれていた。
    親が残りの必須項目（reproduction_digest、diagnosis_result、classification、invariant_affected）を足しても、出来事の証拠の完全一致の検査で拒否され、診断を記録できなかった。
    段階4（プルリクエスト #261）で入れた診断用レビューの経路そのものの欠けである。
  - 直し方: 証拠ファイルには、収集が埋められる出来事の項目（失敗した検証結果の識別と、receipt の識別値）だけを書く。
    manifest_digest と finding_severities は、親自身の診断作業のための収集情報として、別のファイル（trial-diagnosis-collection.json）へ書く。
    この別ファイルは、出来事の証拠として記録されない。
    親が案内される記録コマンドは、これまでどおり証拠ファイルを指す。
- 仕様（`docs/agent/SPEC_EXECUTION_STATE.md` と、テンプレート側の対応する仕様 `template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md`）の該当文を、分け方に合わせて直した。
- 既存の収集テスト（`test_trial_diagnosis_dispatch_and_collect_produce_failure_diagnosis_inputs`）を直した。
  - 証拠ファイルの項目が、出来事の項目のうち収集が埋められる2項目だけであることを確かめる。
  - 収集情報ファイルに、manifest_digest と finding_severities が書かれることを確かめる。
  - 親が、収集が書いた証拠ファイルそのものへ残りの項目を足して、そのファイルから診断を記録できることを確かめる（この指摘の再現そのものである）。

## 検証の結果

- 対象テスト4件（診断の収集と記録、収集時の receipt 再利用の拒否、診断の準備の可否、dispatch claim の连鎖）は合格した。
- テンプレートのそろい方の検査（`scripts/check-copier-template.py`）は合格した。
- 生成元とテンプレート側のファイルが一致し、変更内容も同じであることを確かめた。
- 全体の合否は CI で確定させる。

## 残り

- このプルリクエストがマージされ、Issue #268 の修正もマージされれば、新しい公開（v1.13.2）の前提がそろう。
  公開の進め方（試し取り込みの実施を含む）は、親の指示を待つ。
