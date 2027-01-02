# 定義の組み替え 段階5: 担当定義のモデル変更と、開始済みの試行を閉じる扱いの追加

- Issue: [#322](https://github.com/rectaris/temp_project/issues/322)
- PR: [#323](https://github.com/rectaris/temp_project/pull/323)
- 完了日: 2027-01-02
- 結果: 担当定義のモデル変更と、開始済みの試行を閉じる扱いの追加を行い、確認を終えた。マージは親からの依頼待ちである。
- 記録の種別: 通常（定義の組み替え 段階5の再開始に向けた修正の記録）

## 決めたこと

- 止まった実行の扱いと担当定義のモデルの変更は、1つの PR で直す（ユーザーの決定、2027-01-02 15:52 JST）。
  - 最初の恒常の委任実行（standing-issue318-run1、対象は [Issue #318](https://github.com/rectaris/temp_project/issues/318)）は、書き込み担当の起動で停止した。
    理由は、担当定義が名指すモデル gpt-5.6-terra が、現在のアカウントで使えるモデルの一覧に無いことである。
- 担当定義のモデルは、現在使える唯一の terra 系である gpt-6.1-terra へ変える。
  - ~/.codex/models_cache.json の実物で確かめた。
- 開始済みの試行を閉じる扱いは、新しい出来事の種類 `delegated_attempt_launch_failed` を足す形にした。
  - 予約の取り消し（`delegated_attempt_reservation_cancelled`）が、予約済みの試行について確立した形（新しい出来事の種類、試行回の識別と理由の文章が必須、予約は消費済みのまま、訂正では前の候補も取り除く）を、開始済みの試行へそのまま広げたものである。
  - 閉鎖の証拠の形を広げる案は採らなかった。
    既存の閉鎖の確認すべてへ分岐が入るためである。
- 対象外を明示した。
  - 退役モデル（gpt-5.3-codex-spark）の置き換え先の契約は、SPEC_COPIER_ADOPTION が記録する配布先の取り込み契約であり、変えていない。
  - 分類器の推奨モデルと references/orchestration.md のモデル既定と、native review の経路が名指すモデルは、担当定義ではないため変えていない。

## 変更の概要

- 担当定義のモデルを gpt-5.6-terra から gpt-6.1-terra へ変えた（fast_scoped_worker と scoped_worker）。
  - `.codex/agents/fast_scoped_worker.toml` と `.codex/agents/scoped_worker.toml`、template 側の写しも同じ内容に変えた。
    template 側の `.codex/agents/` は配布側の固定対象ファイルではない。
  - その固定値を検査と配布で使う表もあわせて変えた。
    scripts/update_agent_model_profiles.py、scripts/validate-copier-update.py と template 側の写し、scripts/check-copier-template.py、scripts/check-root-agent-policy.py、tests/assert-generated-semantics.py、tests/smoke.sh の確認である。
  - 変更後の profile 設定ファイルの要約値は、fast_scoped_worker が sha256:079f78427f57a413a53071ab0e6f787b00812021e7760f9da2f7866c8f4cfbdb、scoped_worker が sha256:ee197e034ba4971cf61173261dbf2cfa9e15ad3649777e67723b3cd6da19fb35 である。
- 実行管理の中心（scripts/execution-state-core.py）へ、新しい出来事の種類 `delegated_attempt_launch_failed` を足した。
  - 試行（schema 9）と恒常（schema 10）の両方の fold へ足した。
    証拠は試行回の識別と理由の文章（必須）であり、段階が「開始済み」の試行回にだけ当たる。
    記録すると、開始中の試行回が無くなり、通常の閉鎖（拒否など）が記録できるようになる。
    予約（開始権）は消費済みのまま戻らない。
    診断の記録と環境要因の再試行の消費も変えない。
    訂正の試行回では、置き換えられた前の候補と、そのレビューと検証の受け渡しと適用可能の判断も取り除く。
  - 仕様（docs/agent/SPEC_EXECUTION_STATE.md）へ、出来事の種類の一覧と意味を記録した。
    出来事の種類は schema 9 と schema 10 で同じ12種類になった。
  - 中心の消費者テストへ、trial の fold の確認3件と、standing の CLI 経由の確認1件を足した。
    検証の割り当て（tests/validation-tools-assignment.json）へ4件を登録した。
- 配布側の固定対象ファイル（FROZEN_DISTRIBUTION_FILES の10件）には触れていない。
  中心の変更は開発側だけであり、template 側の写し（template/.project-agent-workflow/scripts/execution-state-core.py）は固定されたままである。
- CHANGELOG.md の未リリース節へ記録を足した。

## 確認の結果

- 対象を絞った確認は合格した。
  - 追加したテスト4件は合格した。
    trial の fold の確認3件（起動失敗で閉鎖できること、予約済みの試行には当たらないこと、訂正の試行回の起動失敗で前の候補が取り除かれること）と、standing の CLI 経由の確認1件（開始済みの試行へ起動失敗を記録し、拒否で閉じて開始権が閉じること）である。
  - 変更が触れたテストのクラス全体は合格した。
    DelegatedWriteTrialTest は61件、StandingDelegatedWriteTest は20件である。
  - python3 scripts/check-copier-template.py と python3 scripts/check-root-agent-policy.py は合格した。
  - tests/test-agent-model-profiles.py は19件が合格した。
  - 検証の割り当ての照合（tests/validation-tools-shard.py shard-1 --check-only）は合格した。
- scripts/lint-project-workflow.sh --static-only を実行した。
  - 静的な検査は合格した。
    この複製の core.hooksPath が /dev/null であるため、最後のフック有効化の検出（ローカルの早いフィードバック層であり、強制の境界ではない）だけが不合格になった。
    CI=1 でその検出を外した実行では、全件合格した（workflow package lint passed）。
- tests/test-copier-adoption.py は合格した。
  tests/test-verify-copier-update.py は96件中1件、tests/test-text-hygiene.py は33件中1件が不合格だった。
  いずれも、段階2から段階4の完了記録に残した、この VM の実行環境だけの問題（Git のラッパーが一時リポジトリの設定を取り除くこと、行末の扱い）と同じ件数と内容である。
- tests/smoke.sh を実行した。
  - 全体実行は、parent authority の材料の時点で、配置の確認がこの環境のファイルシステム（overlay）と合わずに止まった（「relevant attachment is stacked or shadowed」）。
    段階2から段階4で記録した実行環境だけの問題と同じである。
  - --harness-profile-preservation（REQUIRE_COPIER=1）は合格した（harness profile Copier preservation passed）。
- 集約テスト（tests/test-validation-tools.py）の全体実行は、この VM では行っていない。
  全体実行をこの VM で行わないことは所有者が決めた扱いであり（2027-01-02）、全体の確認は PR の CI に任せる。
- 確認した版は、先頭 cb0ef8cb である（この記録の追加より前の状態）。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 開発側の担当定義と実行管理の中心と、その検査と仕様である。
  template 側の `.codex/agents/` は、これから生成・更新されるプロジェクトの担当定義のモデルが gpt-6.1-terra になる。
  配布側の固定対象ファイルには触れていないため、委任の仕組みの配布の固定は変わらない。
  既存の実行の記録の意味は変わらない（新しい出来事の種類は追加だけであり、過去の履歴の再生結果は変わらない）。
- 戻す方法: この PR を取り消すと、担当定義は gpt-5.6-terra へ戻り、開始済みの試行を閉じる扱いも無くなる。
  止まった実行は開いたままになるため、戻す場合はこの実行の扱いを別に決める必要がある。

## 残件

- この PR のマージ（親からの依頼を受けて行う）。
- マージ後に、追加した扱いで止まった実行 standing-issue318-run1 を閉じる（起動失敗の記録と、拒否の閉鎖）。
- 担当定義の要約値が変わるため、[Issue #318](https://github.com/rectaris/temp_project/issues/318) の受け入れ記録を作り直す PR を作る（別の作業単位）。
  作り直した記録は、仕様の文字列を新しい改訂として記録し直し、開始の権利が新しい改訂へ結び付く形にする。
- 受け入れ記録のマージの後、開始の直前の確認を行い、最初の恒常の委任実行を再開始する。
