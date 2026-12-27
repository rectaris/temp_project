# 書き込み委任の受け皿 段階4: 採用の指定と方針の necessity-2 への切り替え

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#224](https://github.com/rectaris/temp_project/pull/224)
- 完了日: 2026-12-24
- 結果: 完了（段階4の指定どおりに方針を切り替えた。試行の許可は発効していない）

## 変更内容

書き込みを行う担当への委任を、例外ではなく方針と実行管理の仕組みの中で正規の形として認める受け皿の段階4（採用）。
設計は作業記録 `DELEGATED-WRITE-VESSEL-DESIGN.md`、判断の記録は `DELEGATED-WRITE-VESSEL-DECISIONS.md`（段階3の反例確認は2026-12-24 に合格し、判断8の採用の指定も同日に確定）。

- 方針（`docs/agent/delegation-policy.json`）を `necessity-2` へ切り替えた。
記録の形は2、既定の形 `parent_direct` と safety の6項目と、所有者の指示、出典、履歴の参照は `necessity-1` と同じ値のまま。
追加項目 `write_delegation` には、設計で定めた試行の値（能力は `bounded_implementation` だけ、担当は Codex の `scoped_worker` と `fast_scoped_worker` だけ、Tier 1 だけ、検証の経路は `vps_handoff` だけ、候補は初回1回と修正1回まで）を入れた。
- 採用コミットには、判断8で指定された `f9521fcbd965cdd62e0c1d1ec6f9645f5a80af2b`（[PR #221](https://github.com/rectaris/temp_project/pull/221) のマージコミット）を書いた。
段階3の反例確認は、このコミットの内容に対して行った。
- 生成元（`template/docs/agent/delegation-policy.json.jinja`）へも、同じ記録の形と `write_delegation` の値を配った。
所有者の指示、出典、採用コミットは生成元には入れていない。
生成されるプロジェクトでは、所有者承認と採用がそろうまで書き込み委任は始まらない。
- テストの材料の用意の仕方を1か所直した（`tests/validation_tools/execution_state_core.py` の `DelegatedWriteTrialTest.policy_v1`）。
この材料は生成元の方針をそのまま `necessity-1` の方針として使っていたため、生成元が `necessity-2` へ進むと材料の形が合わなくなった。
材料の側で `necessity-1` の形（記録の形1と `write_delegation` なし）を明示するようにした。
材料が確かめる内容は変えていない。

## 理由

段階2で実行管理のコードと方針を読む場所が `necessity-2` を読めるようになり、段階3の反例確認で歯止めが実際に効くことを確かめた。
採用は、確認した対象そのものを指定してから方針を切り替える決まりで、判断8でその指定が確定した。
切り替えの変更で変えてよいのは、記録の形と方針の印、採用コミット、`write_delegation` の追加だけで、所有者の指示や safety や履歴の値は変えない。
これは古い記録の照合（`published_policy`）が `necessity-2` への進み方として認める形でもある。

## 検証

- 方針の2ファイルについて、実行管理の定数（`NECESSITY_WRITE_DELEGATION`）と完全に一致すること、元になるファイルと生成元で記録の形・方針の印・既定の形・safety がそろうこと、生成元に所有者に結び付く値が入っていないこと、切り替え前後の差が認められた項目だけであることを、手元で確かめた。
- `python3 scripts/check-copier-template.py` は合格した。
- 対象のテスト（`tests/validation_tools/execution_state_core.py` の `DelegatedWriteTrialTest`、26件）は合格した。
材料の直しの前は1件が不合格で、原因は上の材料の形の食い違いだった。
- 必須検証2件（`tests/smoke.sh` と `scripts/lint-project-workflow.sh`）は、この VM では隔離実行の事前確認が通らないため手元で実行できず、全件の判定は CI に委ねる。

## 影響範囲

- 方針ファイル2件と、検証ツールのテストの材料1か所。
- 既存の schema 8 記録の読み方と意味は変えていない。
方針が `necessity-2` へ進んだ後も、古い記録は記録の形ごとの読み分けで従来どおり読める。
- 試行はまだ始まらない。
試行の開始には、具体的な作業の受け入れ記録が通常の PR で main へ入ることと、所有者がその内容を指定して承認すること（段階5の判断9）が要る。
この変更には、受け入れ記録も試行の承認も含まれていない。

## 残件

- 段階5（最初の試行）: 条件に合う小さい実際の作業を1件新しく切り分け、受け入れ記録を用意し、判断9の承認を受ける。
- 段階6（恒常化の判断）: 試行の結果を見て、続けるか、直して再試行するか、終えるかを決める。

## 追記: CI の不合格への対応（2026-12-25）

最初の CI で、生成したばかりのプロジェクトの中で時代を固定した実行管理の道具を使うテスト（`test_generated_pr_candidate_mapping_preserves_source_and_formal_history`）が不合格になった。
原因は、その道具が読める方針の形が `necessity-1` だけであるのに、材料の用意（`NecessityExecutionTest.setup_policy`）が生成したプロジェクト自身の方針（`necessity-2` へ進んだ形）をそのまま渡していたことだった。
直し方は、上の材料の直しと同じ考え方で、時代を固定した道具を使う材料では `necessity-1` の形を明示して固定するようにした。
検査の側は変えていない。
手元では、生成したプロジェクトと時代を固定した道具の組み合わせで、開始の時点を過ぎて先へ進むことと、対象のテスト26件の合格を確かめた。
この作業環境では git の設定の書き込みを守る仕組みがテストの一部の前提と合わないため、その先の合否は CI で確かめる。

## 関連 Issue

- #183（役割ごとの4軸測定。この作業のテーマ）
- #14（backend の昇格判断）
