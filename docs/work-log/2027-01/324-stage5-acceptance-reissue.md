# 定義の組み替え 段階5: 最初の恒常の委任実行の受け入れ記録の作り直し

- Issue: [#324](https://github.com/rectaris/temp_project/issues/324)
- PR: [#325](https://github.com/rectaris/temp_project/pull/325)
- 完了日: 2027-01-02
- 結果: 受け入れ記録を作り直し、確認を終えた。マージは親からの依頼待ちである。
- 記録の種別: 通常（定義の組み替え 段階5の再開始に向けた記録の作り直し）

## 決めたこと

- 最初の恒常の委任の実行の対象は、段階5の準備で選んだ [Issue #318](https://github.com/rectaris/temp_project/issues/318) のまま変えない。
- 受け入れ記録は、同じ置き場所（docs/agent/delegated-write-executions/318-changelog-stage2-stage3.json）で作り直す。
  - 担当定義の要約値が変わったため、profile_config_digest を変更後の値へ結び付け直す。
  - 開始の権利は、作業の識別と内容の改訂から導かれる固定の識別子である。
    最初の開始の開始権は閉じられたため、仕様の文字列を新しい改訂として記録し直し、新しい開始権へ結び付ける。
- 実行の再開始は、この PR のマージ後に、開始の直前の確認を行ってから行う。
  - 開始の土台は、その時点の main の先頭に固定する。
  - 記録の中の source_head（7f70e34e、[PR #323](https://github.com/rectaris/temp_project/pull/323) のマージコミット）は、その先頭の祖先であることを開始の時点で確かめる。

## 経緯

- 最初の開始（standing-issue318-run1）は、担当定義が名指すモデル gpt-5.6-terra が提供されていないことによる、書き込み担当の起動失敗で停止した。
- ユーザーの決定（2027-01-02 15:52 JST）により、担当定義のモデル変更と、開始済みの試行を閉じる扱いの追加を [PR #323](https://github.com/rectaris/temp_project/pull/323) で行い、マージされた（[Issue #322](https://github.com/rectaris/temp_project/issues/322)、マージコミット 7f70e34e）。
- 止まった実行は、追加した扱いで閉じた。
  delegated_attempt_launch_failed（standing318-event-3）と delegated_attempt_closed（standing318-event-4、outcome は rejected）を記録し、開始権の予約と管理記録の実行の項目が閉じられたことを確かめた。

## 変更の概要

- `docs/agent/delegated-write-executions/318-changelog-stage2-stage3.json` を作り直した。
  - profile_config_digest: sha256:0fe6116a6c67da8e0c768618af28ceef98332a49149a31ae9a739924d41992a0 から、sha256:079f78427f57a413a53071ab0e6f787b00812021e7760f9da2f7866c8f4cfbdb へ変えた。
  - specification: 作り直しの経緯（担当定義のモデル変更に伴う新しい改訂であること、最初の開始は起動失敗で終わり変更は一切行われていないこと）を足した。
  - task_revision_digest: sha256:75a1633ff5ad5c40c390cd8d66c0e20c74cfcac454032cf6517353fce97d2e4b から、sha256:bfc7c7bc6b255de243c7d47f61e0c3c16be6e20ab17ff0c9d7276fe48ca49da6 へ変えた。
    新しい開始権は standing-16e03bf39bcf789d36b01f54591dbde96e5f81e34a9fca5366665ac1ecd6670d である。
  - source_head: e44e8944 から 7f70e34e（[PR #323](https://github.com/rectaris/temp_project/pull/323) のマージコミット）へ変えた。
  - decision_basis: 作り直しの経緯を足した。
  - 作業の内容そのもの（対象、書き込み範囲は CHANGELOG.md だけ、Tier 1、risk は low、ambiguity は low、capability は bounded_implementation、profile は fast_scoped_worker、必須検証は tests/smoke.sh と scripts/lint-project-workflow.sh の2件で経路は vps_handoff だけ、所有者に残された判断は無し）は変えていない。
    方針の同一性（sha256:79ebea9e955e1fee3937c9df4515edb9ab4b04811802f212077383d38df2c145）も変えていない。
- プログラムと、配布側の固定対象ファイルには触れていない。

## 確認の結果

- 対象を絞った確認は合格した。
  - 中心の validate_standing_acceptance で、作り直した記録の形の確認を行った（記録はそのまま返った）。
  - 記録の中の要約値を実物と照合した。
    - 方針ファイルの要約値と、profile の設定ファイル（.codex/agents/fast_scoped_worker.toml）の要約値が、記録の値と一致した。
    - task_revision_digest が、中心の digest 関数で計算した仕様の文字列の要約値と一致した。
    - 新しい開始権が、中心の standing_start_right_id で導いた値と一致した。
    - source_head（7f70e34e）が現在の main の先頭であることを確かめた。
  - python3 scripts/check-copier-template.py と git diff --check は合格した。
- scripts/lint-project-workflow.sh（.venv）を実行した。
  当初は、変更が受け入れ記録（データ）だけであることを理由に lint と smoke を省いたが、完了前に両方を実行することがリポジトリの決まり（AGENTS.md）であり、データだけの変更への免除は無いため、[PR #325](https://github.com/rectaris/temp_project/pull/325) のレビュー指摘を受けて実行し直した。
  - 静的な検査の部分は合格した。
    あわせて --static-only を CI=1 で実行し、全件合格した（workflow package lint passed）。
    この複製の core.hooksPath が /dev/null であるため、通常の実行では最後のフック有効化の検出（ローカルの早いフィードバック層であり、強制の境界ではない）だけが残る。
  - test-agent-eval.py より前のテストファイルは合格した。
  - test-agent-eval.py は255件中、不合格105件とエラー23件とスキップ2件だった。
    原因は bwrap が新しいルートへ proc をマウントできないことであり、段階2から段階5の完了記録に残した、この VM の実行環境だけの問題と同じである（件数も一致する）。
  - 残りのテストファイルはファイルごとに実行した。
    - 合格: test-template-feedback.py（33件）、test-template-feedback-collection.py（35件）、test-development-direction.py（31件）、test-release-weight.py（8件）、test-stale-record-retirement.py（59件）、test-template-feedback-pipeline.py（REQUIRE_COPIER=1）。
    - test-text-hygiene.py は33件中1件が不合格、test-verify-copier-update.py は96件中1件が不合格だった。
      いずれも Git のラッパー（hatch-git）が一時リポジトリの設定を取り除く、実行環境だけの問題であり、従来と同じである。
  - 集約テスト（tests/test-validation-tools.py）の全体実行は、この VM では行っていない。
    全体実行をこの VM で行わないことは所有者が決めた扱いであり（2027-01-02）、全体の確認は PR の CI に任せる。
- tests/smoke.sh を実行した。
  - --harness-profile-preservation（REQUIRE_COPIER=1）は合格した。
  - 全体実行は、parent authority の材料の時点で、配置の確認がこの環境のファイルシステム（overlay）と合わずに止まった（「relevant attachment is stacked or shadowed」）。
    段階2から段階5で記録した実行環境だけの問題と同じである。
- 確認した版は、先頭 311e8fd7 である（この確認の結果の書き直しより前の状態）。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 開発側の受け入れ記録の作り直しだけであり、プログラムの動きは変わらない。
  配布先（生成されたプロジェクト）への影響は無い。
  最初の開始の記録（standing-issue318-run1）は、公開済みの旧い記録の内容を土台の記録として保持しており、この作り直しでは変わらない。
- 戻す方法: この PR を取り消すと、受け入れ記録は旧い改訂へ戻り、再開始はできない状態へ戻る。

## 残件

- この PR のマージ（親からの依頼を受けて行う）。
- マージ後に、開始の直前の確認（管理記録に閉じていない実行が無いこと、対象の [Issue #318](https://github.com/rectaris/temp_project/issues/318) と開いている PR の変更先が重ならないこと）を行い、schema 10 の実行を再開始する。
  開始の時点と実行の結果は、作成元チャットへ報告する。
