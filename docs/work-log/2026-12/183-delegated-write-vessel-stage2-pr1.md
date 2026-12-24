# 書き込み委任の受け皿 段階2 PR1: necessity-2 の読み取りと schema 9 の試行の仕組み

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#221](https://github.com/rectaris/temp_project/pull/221)
- 完了日: 2026-12-24
- 結果: 完了（段階2の3件のうち1件目。方針の値は変えていない）

## 変更内容

書き込みを行う担当への委任を、例外ではなく方針と実行管理の仕組みの中で正規の形として認める受け皿の段階2（定義と実行管理の変更）の1件目。
設計は作業記録 `DELEGATED-WRITE-VESSEL-DESIGN.md`、判断の記録は `DELEGATED-WRITE-VESSEL-DECISIONS.md`（段階1の判断5件は 2026-12-24 に確定、段階2の開始も同日に承認）。

- 方針の読み取り（`scripts/execution-state-core.py` の `necessity_policy`）が、方針の記録の形2（`necessity-2`）を認めるようにした。
既定の形 `parent_direct` と safety の6項目は `necessity-1` と同じ値を必須とし、追加項目 `write_delegation` は設計で定めた試行の値（能力は `bounded_implementation` だけ、担当は Codex の `scoped_worker` と `fast_scoped_worker` だけ、Tier 1 だけ、検証の経路は `vps_handoff` だけ、候補は初回1回と修正1回まで）と完全に一致する場合だけ認める。
- 古い記録の照合（`published_policy`）を、記録の形ごとに読み分けるようにした。
schema 8 の記録が持つ `necessity-1` の方針は、現在の方針が `necessity-2` へ進んだ後も、バージョンの印と `write_delegation` の追加以外の値がすべて一致する場合だけ照合を通す。
それ以外の形の違いは従来どおり拒否する。
- 実行管理に新しい記録の形 schema 9（書き込み委任の試行）を足した。
受け入れ記録（`docs/agent/delegated-write-trials/<issue>-<slug>.json`）の検証、開始（`trial-init`）、イベントの取り込み（`trial-record` と `trial_fold`）、試行の承認の一度だけの予約（登録簿で数え、枠は戻さない）、候補の受け取り時に書き込み範囲と検証の権威の範囲をコミット済みの受け入れ記録で照合する処理を含む。
イベントは、試行の予約、開始、担当の終了、候補の受け取り、親のレビュー、検証の受け渡し記録、適用可能の判断、試行の終了、受け入れ、の9種類。
schema 8 の記録の読み方と意味は変えていない。
- 通常の開始（schema 8 の `init`）は、試行が進行中の間は開始を拒否するようにした。
同時に動く実行は1つだけという決まりを、形をまたいで保つためである。
- そろい方の検査（`scripts/check-copier-template.py`）へ、`write_delegation` が元になるファイルと生成元で一致することの確認と、新しい形の目印（`TRIAL_SCHEMA_VERSION = 9`、`trial_init`、`trial_fold`、`validate_write_delegation`）の確認を足した。
- 実行管理の中心コードは、元になるファイルと生成側の対応ファイルへ同じ内容でそろえた。

## 理由

現在の仕組みは、親が直接製品変更を行う形だけを認め、それ以外の形は機械的に拒否される。
書き込みの委任を通しの試行として認めるには、方針と実行管理の仕組みの側に条件付きの許可を正規の形として足す必要がある。
この PR は、その土台（方針を読む側と、試行の記録の仕組み）を入れるもので、方針の値そのものは変えない。
試行の許可が発効するのは、反例確認と独立レビューと必須検証を通した後の採用の段階である。

## 検証

- 新しいテスト7件（`tests/validation_tools/execution_state_core.py` の `DelegatedWriteTrialTest`）が合格した。
方針 `necessity-1` の読み取りが従来どおりであること、`necessity-2` は定められた許可の値だけを読むこと、古い記録の照合が `necessity-2` への段階だけを通し所有者の指示の変更を拒否すること、受け入れ記録の検証、schema 9 のイベントの取り込み（正常な流れ、予約の上限、修正の回）、CLI 経由の開始と記録の通し（範囲外の候補の拒否、承認の二重使用の拒否、登録簿の閉鎖）を確認した。
- `python3 scripts/check-copier-template.py` は合格した。
- `git diff --check` は合格した。
- 必須検証2件（`tests/smoke.sh` と `scripts/lint-project-workflow.sh`）は、この VM では隔離実行の事前確認が通らないため手元で実行できず、全件の判定は CI に委ねる。

## 影響範囲

- 実行管理の中心コード（`scripts/execution-state-core.py` と `template/.project-agent-workflow/scripts/execution-state-core.py`）、そろい方の検査（`scripts/check-copier-template.py`）、検証ツールのテスト（`tests/validation_tools/execution_state_core.py` と集約入口 `tests/test-validation-tools.py`）。
- 現在の方針（`necessity-1`）の読み取りと、既存の schema 8 記録の意味は変えていない。
方針の値は変えていないため、試行はまだ始まらない。

## 残件

- 段階2の PR 2（方針を読む他の場所: フック、作業ツリーの確認と管理、公開の処理、レビューの入力と修復）。
- 段階2の PR 3（仕様と規則: `references/orchestration.md`、`docs/agent/SPEC_EXECUTION_STATE.md`、`docs/agent/SPEC_WORK_LOG.md`、反例確認の対象の追加）。
- 方針の `necessity-2` への切り替えは、段階3の反例確認と段階4の採用で行う。

## レビュー指摘への対応

- 1回目（5件）: 受け入れコミットの実物確認（実在、祖先関係、変更パスと差分要約値の候補との一致）、修正試行の予約での前の候補のレビュー・引き継ぎ・適用可能フラグの無効化、schema 8 init と trial-init の index ロックでの直列化、検証引き継ぎの部分実行と事前確認失敗の受理、試行登録簿のリポジトリごとの名前分けを行った。
- 2回目（2件）: 検証引き継ぎの再記録で適用可能フラグを無効化し、trial-record で試行の状態に保存されたリポジトリ情報と現在のリポジトリの照合を行うようにした。
- 3回目（3件）: 検証の保護対象を、受け入れ記録の申告だけでなく採用済みの規則から求めるようにした。必須検証のコマンド定義から開始時点の `source_head` でたどれる経路の集合と、共通 selector の分類を開始時に計算して genesis へ固定し、申告は保護対象の追加だけに限る。書き込み範囲が保護対象に触れる場合は開始を拒否し、候補の受け取りでも固定した下限と分類で照合する。あわせて、試行の `parent_review` は、schema 8 のレビュー経路と同じく、親が受領記録と resource manifest の実物を読み、現在の候補と試行への結び付きと manifest から導いた判定を確認してから記録するようにした。さらに、受け入れの記録後に中断して予約が残った場合に、journal と登録簿の対応を確認して閉鎖だけを再開できる `trial-close-reservation` 操作を足した。新しいテスト3件を shard 割り当てへ追加した。
- あわせて、新しいテスト11件を `tests/validation-tools-assignment.json` の shard 割り当てへ追加した（割り当てが無いテストは CI の全 shard で不合格になっていた）。
- 4回目（1件、5043317690）: 下限は、必須検証がディレクトリとして到達した先について、その時点で存在するファイルだけを固定し、ディレクトリ自体を固定していなかった。そのため、その配下へ後から作る新規ファイルは下限にも共通 selector の分類にも当たらず、書き込み範囲として開始できていた（実例: 必須検証が列挙する fixture の `repository` ディレクトリ配下の新規ファイル）。到達したディレクトリ自体も末尾に `/` を付けた項目として下限へ固定し、その配下のパス（開始時点で存在しないものを含む）を、開始時と候補受け取り時の両方で拒否するようにした。新しいテスト3件を shard 割り当てへ追加した。

## 関連 Issue

- #183（役割ごとの4軸測定。この作業のテーマ）
- #14（backend の昇格判断）

## PR

- #221
