# 書き込み委任の試行の仕組みを通常の配布から切り離す（配布側を v1.12.0 の内容で固定）

- Issue: [#288](https://github.com/rectaris/temp_project/issues/288)
- プルリクエスト: [#289](https://github.com/rectaris/temp_project/pull/289)
- 完了日: 2027-01-01
- 結果: 実装が完了（プルリクエストのマージ待ち）
- 記録の種別: 通常

## 決めたこと

- 所有者が 2027-01-01 に、試行の仕組みを通常の配布から切り離す方針を採用した。
  - 試行の仕組みの開発自体は、開発側（ルート側）で続ける。
  - その変更を、通常の公開と配布先への取り込みに含めない。
  - その仕組みの中の不具合は、通常の配布を止める理由にしない。
  - 現在の v1.13.3 の取り込み PR はマージしない。Issue #286・#287 は、この仕組みを実際に使う前に直す対象として扱う。
- 理由は、公開 v1.13.0 から v1.13.3 まで4回とも、配布先4件への取り込みが、配布先では使われていない試行の仕組みへのレビュー指摘で止まったことである。
  その仕組みがテンプレートの一部であるというだけで、配布全体の成立条件になっていた。
- 重くなる形は作らない。
  設定で有効・無効を選べる仕組み、部品ごとに保留を管理する仕組み、通常用と実験用の2系列の公開は、いずれも作らない。
- 実現方法は、相談役（読み取り専用）への相談を経て、配布側の対象ファイルを v1.12.0 の内容で固定する方式を採用した。
  一致の検査から対象を単純に外す方法は、将来の誤編集を見つけられないため採用しなかった。
- 通常の処理にも関係する変更も、配布側では今回いったん戻すことを判断として記録する。
  - レビュー実行へのプロキシ環境変数の引き渡し（native_review_execution.py）。
  - 配置確認の変更（parent_authority.py）。
  - 採用コミットの欠落を拒否する対象を necessity-2 へ広げた変更（pre_tool_hardening_gate.py）。方針が necessity-1 に戻るため、一緒に戻すのが自然である。
  配布先で必要性が確認できた変更は、その変更だけを通常の改善として、固定の基準を更新する手続きで扱う。

## 変更の概要

- 配布側の10ファイルを v1.12.0 の内容とファイルモードへ戻した。
  この10ファイルが v1.12.0 から v1.13.3 の間の配布側の変更のすべてであるため、配布内容全体が v1.12.0 の配布内容と一致する。
  - template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md
  - template/.project-agent-workflow/docs/agent/SPEC_WORK_LOG.md
  - template/.project-agent-workflow/hooks/pre_tool_hardening_gate.py
  - template/.project-agent-workflow/scripts/execution-state-core.py
  - template/.project-agent-workflow/scripts/manage-task-worktrees.py
  - template/.project-agent-workflow/scripts/native_review_execution.py
  - template/.project-agent-workflow/scripts/native_review_inputs.py
  - template/.project-agent-workflow/scripts/parent_authority.py
  - template/.project-agent-workflow/scripts/pr_review_repair.py
  - template/docs/agent/delegation-policy.json.jinja
- 一致の検査を替えた（scripts/check-copier-template.py、scripts/project_workflow/copier_plan_alignment.py）。
  - 対象10ファイルのパスと、内容の要約値（SHA-256）と、Git のファイルモードを、検査側の1か所（FROZEN_DISTRIBUTION_FILES）にまとめた。
    内容の変更、削除、実行属性の変更、シンボリックリンクへの置換を不合格にする。
    要約値は通常の変更で自動更新しない。
  - 対象ファイルについての、開発側と配布側の一致の要求を取り除いた（実行状態の中心ファイル、親の権限のモジュール、作業フォルダの道具、事前確認のゲート、ネイティブレビューのモジュール群、PR レビューの修復モジュール）。
  - 方針ファイルの最初の実例については、開発側の実物との一致に替えて、配布側が schema_version 1、policy_version necessity-1、execution_mode parent_direct であり、write_delegation を含まず、所有者の承認・採用コミット・履歴を持ち込んでいないことを確認する形にした。
- 既存テストの前提を直した（tests/validation_tools/parent_authority.py、tests/validation_tools/native_review_inputs.py）。
  - 配布側の親の権限モジュールは、開発側との一致ではなく、固定した内容の要約値と照合する。
  - 配布側のレビュー実行モジュールは、プロキシ環境変数を引き渡さない形（v1.12.0 の動き）を期待する形にした。引き渡しの確認は開発側で行う。
  - 試行の委任の確保と診断の receipt の確認のテストは、開発側のモジュールだけを対象にした。
  - 配布側の変更を一致の検査が拒否することの確認は、固定の検査が拒否することの確認へ替えた。
- AGENTS.md の「ルートとテンプレートを同じ状態に保つ」決まりへ、この10ファイルの例外を明記した（AGENTS.md の大きさの上限があるため、詳細はこの記録へ置いた）。
  例外の運用は次のとおりとする。
  - 切り離しの対象は Copier が生成・更新する配布内容である。タグの対象となるファイル全体には、開発側の試行のプログラムが残る。
  - 将来、通常の配布に必要な修正が固定したファイルへ及ぶ場合は、固定した配布側の内容を基に必要な修正だけを行い、試行の機能が混入していないことと、通常の処理への影響を確認したうえで、固定の基準（検査側と tests/validation_tools/parent_authority.py の要約値）を同じ変更で更新する。
  - 配布へ戻す見直し条件は、次のすべてがそろったときとする。配布先に具体的な利用予定があること。テンプレート側で実際の委任が開始から終了まで成功していること。中断や失敗から安全に終われることを確認していること。通常の実行と過去の記録への影響を確認していること。効果が保守の負担に見合うこと。
- CHANGELOG.md の未リリース節へ記録した。

## 検証の結果

- 静的検査（scripts/check-copier-template.py）は合格した。
- 固定したファイルの1つへ意図的な変更を加えると検査が拒否し、戻すと合格することを確認した。
- 変更したテスト6件（親の権限のテスト1件、ネイティブレビューのテスト5件）を個別に実行し、すべて合格した。
- validation_tools.parent_authority の test_capable_git_keeps_malformed_query_status は、この実行環境では変更前の状態（v1.13.3 のコミット）でも同じ内容で不合格になることを確認した。
  変更によるものではないため、この変更では直さない。
- テスト全体の実行は CI の分割実行に委ねた。

## 残り

- 公開はしない。この変更は次の通常の変更の公開に乗る。
  公開の重さの判定では重い変更に分類されるが、今回だけの公開はしないという所有者の決定を優先する。
- v1.13.3 の取り込み PR 4件は、理由と再開条件を記録して閉じる（このプルリクエストのマージ後に、作成元が担当する）。
- Issue #286・#287 へ、扱いの変更（この仕組みを実際に使う前に直す対象）を記録する。
- v1.13 系で新規生成したプロジェクトからの更新の互換性は、次回公開までに確認する（Issue #290）。
  このプルリクエストのレビューで指摘が出た（妥当と確認した）。
  生成先の方針ファイルは既存のものが保持される設定のため、方針が necessity-2 のまま、プログラムだけ v1.12.0 相当へ戻る組み合わせが起こり得る。
  対象になるプロジェクトは、確認できる範囲では存在しない（配布先4件は v1.12.0、gakumasu-data は v1.11.0）。
  このプルリクエストは公開を行わないため、固定を含む最初の公開の前提条件として、Issue #290 へ切り分けた。
  既存の方針や承認の記録を自動で巻き戻す対応はしない。
- 版を指定しない新規生成では v1.13.3 が選ばれ続ける。この期間に新規生成する場合は v1.12.0 の明示を案内する。
