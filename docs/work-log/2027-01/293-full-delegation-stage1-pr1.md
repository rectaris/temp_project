# 定義の組み替え 段階1 PR-1: 方針の世代の解釈の分離と共通の判定の土台作り

- Issue: [#293](https://github.com/rectaris/temp_project/issues/293)
- 完了日: 2027-01-01
- 記録の種別: 通常

## 決めたこと

- 定義の組み替え（全面委任、ADR-D025）の段階1は、所有者の判断1（2027-01-01、選択肢A: 設計文書4.2の範囲での恒常の書き込み委任を含める）を受けて実施する。
段階0は、この判断により完了した。
- PR-1 で確定値として固定する2点は、次のとおりである。
  - 既定の実行の形を表す値の名前は `codex_coordinated`（設計文書4.1の「名称は実装時に確定」に従い、相談役の案を採用した）。
  - 恒常の許可の場合の `write_delegation` の固定値は、設計文書4.2の範囲である。
state は `standing`、Tier は 1 だけ、capability は `bounded_implementation` だけ、profile は `scoped_worker` と `fast_scoped_worker` だけ、risk と ambiguity はどちらも `high` を含まないこと、検証の経路は `vps_handoff` だけ。
項目の並びと形は、necessity-2 の固定値にそろえた。
- 段階1の各 PR と、Issue #286・Issue #287 の修正の順序は、状態ファイル（FULL-DELEGATION-IMPLEMENTATION-STATE.md）の「実施の順序」に従う。
同じ中心ファイルに触れるため、並行には進めない。

## 変更の概要

- 実行管理の中心（scripts/execution-state-core.py）に、方針の新しい世代 necessity-3 の読み取りを足した。
  - 定数を足した（`NECESSITY_POLICY_VERSION_3`、`NECESSITY_POLICY_KEYS_V3`、`STANDING_EXECUTION_MODE`、`NECESSITY_WRITE_DELEGATION_STANDING`）と、恒常の許可の固定値を確認する処理（`validate_standing_write_delegation`）。
  - 方針の形の確認を、共通の処理 `necessity_policy_shape` として切り出した。
世代ごとの、項目の集合、版の印、実行の形、書き込み委任の許可の固定値を、1か所で解釈する。
`necessity_policy` はこの共通の処理を使う形へ替えた。
necessity-1 と necessity-2 の受け付けの条件は変えていない。
  - 許可される開始の判定を、共通の処理 `necessity_policy_permissions` として切り出した。
necessity-1 は親の直接実行だけ、necessity-2 は親の直接実行と試行の開始、necessity-3 は恒常の委任の開始だけを認める。
necessity-3 で親の直接実行の開始を認めないのは、設計文書4.3（条件で拒否された作業は止めて報告し、親が肩代わりしない）による。
  - 過去の記録の照合（`published_policy`）に、necessity-2 から necessity-3 への1段を足した。
この1段で変わってよい項目は、版の印（schema_version と policy_version）、実行の形（parent_direct から codex_coordinated）、write_delegation の state（trial から standing）だけである。
それ以外の項目（所有者の指示、安全の固定値、過去の記録への参照など）が変わった場合は拒否する。
世代を飛ばす変更（necessity-1 から necessity-3）と、格下げ（necessity-3 から necessity-2）も拒否する。
- テスト（tests/validation_tools/execution_state_core.py の DelegatedWriteTrialTest）に、確認を3件足した。
あわせて、新しいテスト3件をシャード割り当て表（tests/validation-tools-assignment.json）へ登録した。
割り当て表に無いテストがあると CI の validate-tests-tools が止まるためであり、前例（Issue #278 の修正）と同じ形で、近い性質の既存テストと同じシャードへ行を足した。
  - necessity-3 の方針が、固定値どおりの場合だけ読み取れること（試行の state のまま、親の直接実行の形、profile の削減、版の印の食い違いは拒否）。
  - published_policy が、necessity-3 への1段だけを受け付けること（所有者の指示の変更、世代の飛ばし、格下げは拒否）。
  - 許可される開始の判定が、世代ごとに上記のとおりになること。
- 方針ファイル（docs/agent/delegation-policy.json）の値は変えていない。
necessity-3 での開始の処理は足していない（段階1の PR-2 で、schema 10 の記録の形と合わせて足す）。
- 配布側の固定対象ファイル（Issue #288）には触っていない。
そろい方の検査（scripts/check-copier-template.py）が中心ファイルに対して行う文字列の確認は、方針の世代の定数を含んでいないため、この変更での検査側の更新は要らなかった。

## 確認の結果

- 対象を絞った確認を行い、全体の確認は PR の CI に任せた。
  - 新しいテスト3件と、既存の方針のテスト3件（necessity-1 の読み取り、necessity-2 の読み取り、necessity-2 への1段）が合格した。
  - DelegatedWriteTrialTest の全体が合格した。
  - 対象ファイル2件の Python の lint（scripts/lint-python.py を、この複製の .venv で実行）が合格した。
  - scripts/check-copier-template.py が合格した。
- PR の CI の最初の実行では、validate-tests-tools の全シャードが不合格になった。
理由は、新しいテスト3件がシャード割り当て表に無いことであり、テスト自体の失敗ではない。
割り当て表へ登録し、シャードの照合（tests/validation-tools-shard.py の --check-only）が通ることを確認して、再実行に回した。
- レビューで指摘が1件（P2）あった。
方針の読み取りを necessity-3 へ広げたことで、既存の親の直接実行の開始の経路（necessity_init）が、necessity-3 の方針でも schema 8 の実行を作れてしまう、という内容である。
妥当と確認した。
対処として、necessity_init で方針の読み取りの直後に necessity_policy_permissions の parent_direct_start を確認し、許可されていない世代では拒否するようにした（コミット 57c4b9e4、CI の自動修復による対応をこちらで検証した）。
回帰テスト（test_necessity_admission_refuses_parent_direct_under_necessity3）も追加され、対象を絞った実行で合格を確認した。
そのテストもシャード割り当て表へ登録した。

## この変更に含めないこと

- 公開はしない。
- 完了記録の索引（docs/work-log/index.md）は触らない。
索引は生成して別途まとめて更新する決まりであるため。
- schema 10 の記録の形の追加は PR-2、Issue #286・Issue #287 の修正は PR-FIX-286-287 で、それぞれ順序に従って行う。
