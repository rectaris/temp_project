# 定義の組み替え 段階5: 独立レビューの振り分けの経路への恒常（schema 10）の受け付けの実装

- Issue: [#330](https://github.com/rectaris/temp_project/issues/330)
- PR: [#331](https://github.com/rectaris/temp_project/pull/331)
- 完了日: 2027-01-02
- 結果: 振り分けと収集への恒常の受け付けの実装と確認を終えた。マージは親からの依頼待ちである。
- 記録の種別: 通常（定義の組み替え 段階5の再開始に向けた、独立レビューの振り分けの受け付けの実装の記録）

## 決めたこと

- 恒常の分岐は、試行（schema 9）の分岐と対称な形にした。
  - claim の識別は、実行、開始権、attempt、候補へ結び付ける。
    試行の承認識別に当たる位置に開始権を置き、振り分けのたびに作り直されるレビュー担当セッションは識別に含めない（試行と同じ理由である）。
  - 診断の収集では、試行と同じく、証拠ファイルには収集が埋められる項目（失敗した受け渡し、receipt、basis receipt の各要約値）だけを書き、残りの項目（再現の要約値、診断の結果、分類、不変条件への影響）は親が自分の診断作業からそのファイルへ完成させる形にした。
    manifest の要約値と所見の重大度は、別の収集ファイルへ分ける。
- 中心（scripts/execution-state-core.py）と入力の準備（scripts/project_workflow/native_review_inputs.py）には触れていない。
  どちらの恒常の受け付け（validate_standing_review_receipt、standing-record の parent_review と failure_diagnosis、_prepare_standing、_standing_current_inputs）も実装済みであり、不足は振り分けと収集の分岐だけだったためである。
- 仕様（docs/agent/SPEC_EXECUTION_STATE.md）の schema 10 の項へ、この経路の位置づけを1文で記録した。
  試行の項にある経路の説明と対称な内容であり、新しい規則は足していない。

## 経緯

- 採用（[PR #319](https://github.com/rectaris/temp_project/pull/319)）の後、最初の開始（standing-issue318-run1）は担当定義のモデルが提供されていないことによる起動失敗で停止し、[PR #323](https://github.com/rectaris/temp_project/pull/323) の修正と受け入れ記録の作り直し（[PR #325](https://github.com/rectaris/temp_project/pull/325)）の後に再開始（run2）を試みたが、開始の確認が中心コードの変更を理由に拒否した。
- 再採用（[PR #327](https://github.com/rectaris/temp_project/pull/327)）と受け入れ記録の再発行（[PR #329](https://github.com/rectaris/temp_project/pull/329)）の後、再開始（standing-issue318-run3）は開始できた。
  書き込み担当が CHANGELOG.md へ指定の5項目を追記し、差分は固定内容とバイト単位で一致して、候補の受け取りまで進んだ。
- その先の親の独立レビューの実行が、定義の確認で拒否された。
  応答は `standing delegated-write native dispatch is not admitted by this route` である。
  段階1の作業では入力の準備までを行い、振り分けは段階5の準備で扱うとされていたが、準備では入力の分岐の確認までで、振り分けの受け付けは実装されていなかった。
- ユーザーが決定した（2027-01-02 21:59 JST）: 振り分けの受け付けを実装し、実行 run3 は閉じて開始し直す。
  この PR は、そのうちの受け付けの実装である。

## 変更の概要

- `scripts/project_workflow/native_review_execution.py` へ、恒常の分岐を足した。
  - dispatch: 恒常の目的は review と diagnosis だけとし、計画に結び付く入力を拒否する。
    レビュー担当セッションを振り分けの前に作り、準備へその要約値を渡し、実行はそのセッションの再開として行う。
    記録には、開始権、attempt、候補の要約値、セッション、候補の作業場所を固定し、診断の場合は失敗した受け渡しと basis receipt の結び付けも固定する。
  - collect: 恒常の receipt を中心の validate_standing_review_receipt で検証し、standing-record の parent_review と failure_diagnosis が消費する証拠と、親のコマンドを出す。
    診断では、記録済みの receipt の再利用を拒否する鮮度確認を、試行と同じ形で行う。
  - 補助の関数として、standing_binding、standing_diagnosis_link、require_fresh_standing_diagnosis_receipt を、試行の対応物と対称な形で足した。
    claim の識別（_claim_record）へ恒常の分岐を足した。
- `tests/validation_tools/native_review_inputs.py` へ、テストを4件足した。
  - test_standing_dispatch_and_collect_admit_parent_review: 恒常の振り分けと収集の往復。
    収集が出した親のコマンドを実行し、記録へレビューが入ることまで確かめる。
  - test_standing_diagnosis_dispatch_and_collect_produce_failure_diagnosis_inputs: 診断の往復。
    親が証拠ファイルを完成させて failure_diagnosis を記録できることまで確かめる。
  - test_standing_dispatch_claim_ignores_the_fresh_reviewer_session: claim の識別がセッションに依らないこと。
  - test_standing_diagnosis_collect_refuses_a_recorded_receipt: 診断 receipt の鮮度確認。
  - あわせて、レビュー担当 profile を土台のコミットへ含む恒常の fixture（standing_dispatch_fixture）と、診断ホールドの fixture（standing_diagnosis_hold_fixture）を足した。
- `docs/agent/SPEC_EXECUTION_STATE.md` の schema 10 の項へ、経路の位置づけを記録した。
- `CHANGELOG.md` の未リリース節へ記録を足した。
- プログラムのうち中心と入力の準備には触れていない。
  配布側の固定対象ファイル（[Issue #288](https://github.com/rectaris/temp_project/issues/288)）にも触れていない。

## 確認の結果

- 対象を絞った確認は合格した。
  - 追加したテスト4件は、すべて合格した。
  - 近くの既存テスト6件（試行の振り分けと収集、試行の claim、試行の診断の3件、恒常の準備、試行の準備）も合格し、後戻りは無い。
  - python3 scripts/check-copier-template.py は合格した。
  - git diff --check は合格した。
- scripts/lint-project-workflow.sh（.venv）を実行した。
  - 静的な検査の部分は合格した（copier template static check、Ruff、tracked text hygiene、triage coverage、external-service policy、root agent policy、各 self-test）。
  - スクリプトは test-agent-eval.py の時点で止まった。
    255件中、不合格105件とエラー23件とスキップ2件であり、段階2から段階5の完了記録に残した件数と一致する。
    原因は bwrap が新しいルートへ proc をマウントできないことであり、この VM の実行環境だけの問題である。
- tests/smoke.sh を実行した。
  - 全体実行は、配置の確認（overlay: relevant attachment is stacked or shadowed）で止まった。
    従来の完了記録と同じ、実行環境だけの問題である。
  - --harness-profile-preservation は合格した。
- 集約テストの全体実行は、この VM では行っていない（ユーザーの決定、2027-01-02）。
  全体の確認は、この PR の CI に任せる。

## CI の不合格と修正（2027-01-02、マージ担当）

- 先頭 558b6a0b の CI で、validate-tests-tools の全 shard（1から6）と ci-gate が不合格になった。
  原因は、追加したテスト4件が shard の割り当て表（tests/validation-tools-assignment.json）へ登録されておらず、割り当て照合が「unassigned test IDs」で全 shard を止めたことである。
  テスト自体の不合格ではない。
- 修正として、4件のテスト ID を割り当て表へ追加した。
  秒数はこの VM で実測した値（0.83、38.39、34.07、16.4）を使い、割り当て先は従来の追加の例に倣い shard-1 とした。
- 修正後の確認: python3 tests/validation-tools-shard.py shard-1 --check-only が合格し、集約の1106件すべてが割り当て済みになった。
  追加したテスト4件は、この VM で個別に実行して合格している。
  全体の確認は、この PR の CI に任せる。

## 残りの作業

- この PR のマージ（親からの依頼を受けて行う）。
- マージの後、このファイルが採用コミットへ結び付く native の依存の1つであるため、コントローラの再採用の PR と、受け入れ記録を作り直す PR を順に作り、それぞれのマージを親からの依頼で受ける。
- 実行 standing-issue318-run3 の閉鎖。
  候補を受け取り済みの段階の実行を閉じる形は、既存の閉鎖の形（delegated_attempt_closed、outcome は rejected）にあることを実物で確かめた。
  候補を受け取った時点で open_attempt は無く、診断ホールドも無く、未閉鎖であるため、その形で閉じられる。
  閉鎖は再開始より前に行う。
- すべてが main へ入った後、新しい実行で [Issue #318](https://github.com/rectaris/temp_project/issues/318) を開始し直し、最後まで進める。
