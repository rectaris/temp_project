# 書き込み委任の受け皿 段階5: 最初の試行の受け入れ記録の用意

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)（テーマ）、[#225](https://github.com/rectaris/temp_project/issues/225)（試行の対象作業）
- プルリクエスト: [#226](https://github.com/rectaris/temp_project/pull/226)
- PR: [#226](https://github.com/rectaris/temp_project/pull/226)
- 完了日: 2026-12-25
- 結果: 完了（受け入れ記録を用意し、実行管理の検証を通した。試行はまだ始まっていない）

## 変更内容

書き込みを行う担当への委任を、例外ではなく方針と実行管理の仕組みの中で正規の形として認める受け皿の段階5（最初の試行）の準備。
設計は作業記録 `DELEGATED-WRITE-VESSEL-DESIGN.md`、判断の記録は `DELEGATED-WRITE-VESSEL-DECISIONS.md`。

- 試行の対象作業の work-item Issue [#225](https://github.com/rectaris/temp_project/issues/225) を作った。
対象は、`CHANGELOG.md` の「未リリース」の節へ、[PR #221](https://github.com/rectaris/temp_project/pull/221)（段階2）と [PR #224](https://github.com/rectaris/temp_project/pull/224)（段階4の方針の切り替え）の変更を、既存の節の書式で記録する作業である。
最初の候補（`SKILL.md` の案内を直す作業）は、検証の権威にあたる経路の算出で保護範囲に入ったため取り下げ、候補を決める前に算出を行う形で選び直した結果の候補である。
- 受け入れ記録 `docs/agent/delegated-write-trials/225-changelog-unreleased-221-224.json` を作った。
  - 守るべき条件は1つ（「未リリース」の節に PR #221 と PR #224 の変更が既存の書式で記録され、それ以外の節が変わらないこと）。
  - 書き込み範囲は `CHANGELOG.md` の1ファイルだけ、Tier 1、risk と ambiguity はどちらも low。
  - 担当は Codex の `fast_scoped_worker` で、profile の設定ファイル（`.codex/agents/fast_scoped_worker.toml`）の要約値を記録した。
  - 検証は、対象を絞った検証が `python3 scripts/check-copier-template.py`、正式な検証が必須検証2件（`tests/smoke.sh` と `scripts/lint-project-workflow.sh`）で、経路は `vps_handoff`。
  - 候補は初回1回と修正1回まで。
  - 宣言した土台（`source_head`）は、作成時点の main の先頭 `89cdb8e4940e388d6ac2b2a2985a4cb7a5ea2134`（PR #224 のマージコミット）。
  - 試行の承認 ID は `trial-approval-issue225`。

## 理由

段階5の流れは、対象作業の Issue、受け入れ記録を通常の PR で main へ入れること、所有者がその内容を指定して承認すること（判断9）、試行の開始、の順である。
この PR は、受け入れ記録を main へ入れる準備までを行う。
実行の途中で信じるのは、コミットされた受け入れ記録と所有者の個別の承認だけであり、Issue の本文は実行の根拠にしない。

## 検証

- 受け入れ記録が、採用された実行管理のコードの検証（`validate_trial_acceptance`）を通ることを確かめた。
- 権威の範囲の算出を、土台 `89cdb8e4` でやり直した。
採用された実行管理のコード（`trial_authority_floor`）による保護範囲は 1,562 件で、`CHANGELOG.md` はその範囲に入らず、共通の分類（`trial_authority_classified`）にも触れなかった。
保護範囲そのものは、試行の開始時に実行管理が土台から算出して要約値で固定する。
受け入れ記録に宣言する範囲は、保護を足すためだけに使い、必須検証のコマンド定義2件（`scripts/lint-project-workflow.sh` と `tests/smoke.sh`）を入れた。
- 必須検証2件は、この VM では隔離実行の事前確認が通らないため手元で実行できず、全件の判定は CI に委ねる。

## 影響範囲

- 受け入れ記録1件と、この完了記録だけである。
製品の振る舞い、方針、実行管理のコードは変えていない。
- 試行はまだ始まらない。
試行の開始には、この PR のマージと、所有者が受け入れ記録の内容を指定して承認すること（判断9）が要る。

## 残件

- 判断9（最初の試行の具体的な承認）: Issue #225、受け入れ記録、実行の土台、使う profile を指定して承認する。
- 段階6（恒常化の判断）: 試行の結果を見て、続けるか、直して再試行するか、終えるかを決める。

## 関連 Issue

- #183（役割ごとの4軸測定。この作業のテーマ）
- #225（試行の対象作業）
- #14（backend の昇格判断）
