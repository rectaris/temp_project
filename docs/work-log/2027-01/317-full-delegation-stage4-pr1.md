# 定義の組み替え 段階4 PR-S4-1: 方針の世代の採用（necessity-3 への切り替え）

- Issue: [#317](https://github.com/rectaris/temp_project/issues/317)
- PR: [#319](https://github.com/rectaris/temp_project/pull/319)
- 完了日: 2027-01-02
- 結果: 完了
- 記録の種別: 通常（定義の組み替え 段階4の段階記録）

## 決めたこと

- 採用そのものの決定の出所は、次のとおりである。
  - 2026-12-31 に、ユーザーが定義の組み替えの設計の採用を決定した。
  - 2027-01-01 に、ユーザーが判断1（定義の組み替えに、設計文書4.2の範囲での恒常の書き込み委任を含む）を決定した。
  - 制度への承認の有効範囲と、再承認の条件と、失効の方法は、段階4の実施計画（FULL-DELEGATION-STAGE4-PLAN.md）の3章で確定した。
- 段階4の採用の形は、段階4の実施計画（FULL-DELEGATION-STAGE4-PLAN.md）で確定した形とした。
  - 開発側の方針ファイル（docs/agent/delegation-policy.json）を necessity-3 の形へ切り替える。
  - controller_adoption_commit には main の先頭 e44e89440b3d0ce4a3812742c721f4fe2a52a7e0（PR #316 のマージコミット）を名指す。
  - owner_instruction と owner_source と historical_references と unknown_historical_consumption と safety は現在の値のまま残す。
    - 過去の記録の移行の照合（中心の published_policy）が、世代の項目と write_delegation と controller_adoption_commit 以外のすべての値の同一性を求めるためである。
- 制度への承認の有効範囲は、採用された方針の内容（バイト列）と採用コミットに結び付き、その採用が続く間は有効とし、作業ごとの再承認は不要とした。
  - 承認が及ぶのは、方針が名前を挙げる許可範囲（設計4.2の範囲）だけである。
- 再承認の条件を次のとおりとした。
  - 世代交代、許可範囲の拡大、safety の変更、所有者の項目の変更は、新しい制度への承認として、改めて所有者の承認が要る。
  - controller_adoption_commit だけを替える再採用も、所有者が承認する PR の経路で行い、許可範囲が変わらないため、制度への承認は引き継がれる。
- 新しい開始を止める手段は、方針の世代を necessity-3 のまま保ち、controller_adoption_commit を未設定に戻す形（採用待ちの状態）とした。
  - この状態では、採用を求めるすべての開始（schema 8、9、10）が拒否され、試行と親の直接実行は再開しない。
  - 親の直接実行へ自動的に戻す形にはしない（設計文書10章）。
  - 制度そのものを終える場合は世代交代として扱い、改めて所有者の承認が要る。
  - 始まっている実行は、始まったときの規則で終結させる。
- 生成先（配布されたプロジェクト）で番号つき計画の入口を閉じるかどうかは、この PR の対象外とした。
  - 配布側の固定が続く間は対象外であり、固定を含む最初の公開の判断のときに合わせて決める。
  - 生成先は、固定された v1.12.0 の配布内容（necessity-1 の世代）で動いている。
- 当初2つに分けていた作業単位（採用そのものと、止める手段と確定事項の文書化）は、ユーザーの決定（2027-01-02、段階4と段階5の圧縮）により、この PR にまとめた。
  - 最初の委任実行までの PR 数を減らすためである。

## 変更の概要

- docs/agent/delegation-policy.json を necessity-3 の形へ切り替えた。
  - schema_version 3、policy_version necessity-3、execution_mode codex_coordinated、write_delegation の state は standing とし、そのほかの write_delegation の項目は設計4.2の範囲のままである。
  - controller_adoption_commit に e44e89440b3d0ce4a3812742c721f4fe2a52a7e0 を入れた。
- tests/validation_tools/execution_state_core.py へ、schema 9（試行）の開始が necessity-3 の採用後に拒否されるテストを1件足した。
  - schema 8 の開始の拒否は、既存のテスト（test_necessity_admission_refuses_parent_direct_under_necessity3）で確認済みである。
- tests/validation-tools-assignment.json へ、新しいテストを登録した（shard-1、20.0秒）。
- docs/agent/SPEC_EXECUTION_STATE.md の standing の節へ、採用の有効範囲と再承認の条件と失効と停止の手順を足した。
  - 冒頭の「方針は necessity-2 のまま」という文は、採用済みの事実へ直した。
- references/orchestration.md へ、問題が出た場合に新しい開始を止める運用の手順を足した。
  - 冒頭の「採用までは試行の規則で続ける」という文は、採用済みの事実へ直した。
- CHANGELOG.md の未リリース節へ、この採用の記録を足した。
- 制御対象ファイル（実行管理の中心、check-agent-log-manifest.py、plan_validation_commands.py、worktree_guard、template 側の agent_log_manifest.py と check-agent-log-manifest.py、docs/agent/spec-index.yaml）と、配布側の固定対象ファイルには触れていない。

## 確認の結果

- 対象を絞った確認は合格した。
  - 新しいテスト1件と、近くの既存テスト5件（移行の照合、世代ごとの権限、necessity-3 の形の読み取り、採用コミットが無い方針での恒常の開始の拒否、necessity-3 での親の直接実行の拒否）を実行した。
  - 割り当て表と集約の照合は合格した（全体1098件、未登録なし、重複なし、古い登録なし）。
  - scripts/check-copier-template.py と git diff --check は合格した。
- 採用後の実物の読み取り確認は合格した（作業した複製で、コミット 6a0a522b を対象に実施）。
  - 方針は necessity-3 として採用読み取りができ、execution_mode は codex_coordinated、write_delegation の state は standing、controller_adoption_commit は e44e89440b3d0ce4a3812742c721f4fe2a52a7e0 である。
  - 共通の判定は、parent_direct_start が false、trial_start が false、standing_start だけ true を返した。
  - 制御対象ファイルの照合（necessity_verify_control）も合格した。
- scripts/lint-project-workflow.sh（.venv）を実行した。
  - 静的な検査の部分と、test-agent-eval.py より前のテストファイルは合格した。
  - スクリプトが test-agent-eval.py の時点で止まったため、残りのテストファイルをファイルごとに実行した。
    - 合格: test-template-feedback.py（33件）、test-template-feedback-collection.py（35件）、test-development-direction.py（31件、スキップ1件）、test-release-weight.py（8件）、test-stale-record-retirement.py（59件）、test-template-feedback-pipeline.py（1件）。
    - test-agent-eval.py は255件中、不合格105件とエラー23件とスキップ2件だった。
    - test-text-hygiene.py は33件中1件が不合格だった。
    - test-verify-copier-update.py は96件中1件が不合格だった。
  - 不合格はいずれも、段階2と段階3で記録した、この VM の実行環境だけの問題である。
    - bwrap が新しいルートへ proc をマウントできないこと（test-agent-eval.py）。
    - Git のラッパー（hatch-git）が一時リポジトリの設定を取り除くこと（autocrlf の確認と clean フィルターの確認）。
  - これらの種類は、PR の CI では合格している。
- tests/smoke.sh を実行した。
  - --harness-profile-preservation（REQUIRE_COPIER=1）は合格した。
  - 全体実行は、parent authority の材料の時点で、配置の確認がこの環境のファイルシステム（overlay）と合わずに止まった。
  - 段階2と段階3で記録した、実行環境だけの問題と同じである。
- 集約テスト（tests/test-validation-tools.py）の全体実行は、この VM では行っていない。
  - 全体実行をこの VM で行わないことは所有者が決めた扱いであり（2027-01-02）、全体の確認は PR の CI に任せる。
- 確認した版は、先頭 06f9151c である（この記録への補完より前の状態）。
- PR の CI は、先頭 06f9151c で全件完了し、不合格は無かった。
  CI の実行: https://github.com/rectaris/temp_project/actions/runs/53251447570

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: このリポジトリの開発側の方針と、その解釈である。
  採用後は、schema 8 と schema 9 の新しい開始は拒否され、schema 10 の開始が採用済みの方針のもとで可能になる。
  配布先（生成されたプロジェクト）への影響は無い。
  配布側の方針は固定により necessity-1 のままである。
- 戻す方法: 新しい開始を止める場合は、方針の世代を necessity-3 のまま保ち、controller_adoption_commit を未設定に戻す変更を、所有者の承認で採用する（仕様へ記録した手順）。
  この PR 自体を取り消す場合は、方針が necessity-2 へ戻り、移行の照合の規則により過去の記録の読み取りは保たれる。

## 残件

- 段階5（最初の恒常の委任の実行）: 候補（[Issue #318](https://github.com/rectaris/temp_project/issues/318)）の受け入れ記録を用意し、通常の PR で main へ入れてから、最初の実行を開始する。
- 段階4の完了の判定は、この PR のマージ後に、実施計画の完了の条件に従って状態ファイルへ記録する。
- 固定を含む最初の公開の前に、[Issue #290](https://github.com/rectaris/temp_project/issues/290) の最終確認（最終候補で対処が効くことの確認）を行う。
