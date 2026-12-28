# 上流対応 段階4: 試行の診断用レビューの経路

- Issue: [#254](https://github.com/rectaris/temp_project/issues/254)
- プルリクエスト: [#261](https://github.com/rectaris/temp_project/pull/261)
- 完了日: 2026-12-28
- 結果: 実装が完了（プルリクエストのマージ待ち）
- 記録の種別: 通常

## 決めたこと

- 進め方は、所有者の決定（2026-12-27、取り込みを止めて上流で直して出し直す）と、Issue #254 の段階の計画に従う。
  この記録は、段階4（指摘1）の実施記録である。
- 設計は、段階4の設計文書と、相談役（Codex の最新の Astra、読み取り専用）への相談で決めた。
  判断は3件とも推奨どおりである。
  診断の dispatch は前の receipt でつなぎ、回数の上限は設けない。
  再現の証拠は dispatch の時点では結び付けない。
  collect は診断用の証拠ファイルを書き出し、親が出来事の証拠ファイルを完成させる。
- 既存の記録（receipt、管理記録、試行の記録ファイル）の形式は変えない。
  packet の項目と receipt の形式も変えず、依頼文の前文だけを変える。

## 変更の概要

- `scripts/project_workflow/native_review_inputs.py` と `scripts/project_workflow/native_review_execution.py` を変更した（テンプレート側の対応ファイルへも同じ変更を入れた）。
  - 試行の native review に目的 `diagnosis` を足した。
    準備の入口は、診断の場合に限って、実行が active、候補がある、閉じていない、開始中の試行回が無い、診断待ちが固定されている、確定した診断の結果が無い、という状態でのみ通す。
    決着しなかった診断が記録済みでも、診断待ちが固定されたままなら次の診断を通す。
    親レビューの入口の条件は、目的 review の場合だけに残した。
  - 準備は、診断の場合も同じ packet を作り、依頼文の前文だけを変えて、失敗した検証結果の識別（handoff の出来事の要約値）と、失敗の分類が内容であることをレビューアーへ伝える。
  - dispatch は、記録の trial の部分へ、失敗した handoff の要約値と basis の receipt の要約値（記録済みの診断があればその receipt、無ければ失敗前の親レビューの receipt、どちらも無ければ空）を残す。
    claim のキーは、実行・承認・試行回・候補の同一性に、目的 diagnosis と、この2つの要約値を加えて作る。
    同じ失敗への診断の dispatch は、診断が記録されるまで1回だけになる。
    診断が記録されると basis が変わり、次の診断のキーが変わる。
  - collect は、claim のキーを dispatch の記録に保存された値だけから再計算する。
    あわせて、receipt の要約値が、記録済みの親レビューの receipt と以前の診断の receipt のどちらとも違うことを確かめる。
    receipt と診断用の証拠ファイル（handoff の要約値、receipt の要約値、manifest の要約値、所見の重大度）を書き出し、親へのコマンドは trial-record の failure_diagnosis 形式で出す。
    証拠ファイルの残りの項目（再現の要約値、診断の結果、分類、不変条件への影響）は親が完成させる。
- 仕様（`docs/agent/SPEC_EXECUTION_STATE.md` と、テンプレート側の対応する仕様 `template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md`）へ、診断用レビューの入口の条件、claim のキーの作り方、collect の確認と出すものを書き足した。
- テストを4件足した。
  - `test_trial_prepare_diagnosis_passes_only_under_the_diagnosis_hold`: 診断待ちの試行で目的 diagnosis の準備が通り、目的 review の準備は拒否されること。
    診断待ちでない試行では目的 diagnosis も拒否されること。
  - `test_trial_diagnosis_dispatch_and_collect_produce_failure_diagnosis_inputs`: 診断の dispatch と collect の通しで、failure_diagnosis 用の receipt と証拠が出て、親が診断を記録できること。
    決着しなかった診断の後は診断待ちが固定されたままになることも確かめる。
  - `test_trial_diagnosis_dispatch_claim_chains_on_the_basis_receipt`: 同じ失敗への2回目の診断 dispatch が、診断の記録前に拒否されること。
    basis が変われば別の claim になることと、親レビューとは claim が当たらないことも確かめる。
  - `test_trial_diagnosis_collect_refuses_a_recorded_receipt`: 診断の receipt の要約値が失敗前の親レビューの receipt と同じ場合に、collect の確認が拒否すること。
    以前の診断の receipt と同じ場合も拒否し、新しい receipt は通ることも確かめる。
  - あわせて、テスト配分表（`tests/validation-tools-assignment.json`）へ4件を登録した。

## 検証の結果

- 追加したテスト4件は合格した。
- 変更した経路に触れる既存のテスト4件（試行の packet の到達、試行の dispatch claim がセッションに依らないこと、候補が無い場合などの準備の拒否、試行の dispatch と collect の通し）は合格した。
- テンプレートのそろい方の検査は合格した。
  テスト配分表の照合も合格した。
- 生成元とテンプレート側のファイルが一致し、変更内容も同じであることを確かめた。
- 全体の合否は、このプルリクエストの CI で確定する。

## 残り

- Issue #254 の段階5（指摘6）は、別のプルリクエストで続ける。
- 6件すべてがそろった後に、新しい公開（v1.13.1 が候補）を行う。
