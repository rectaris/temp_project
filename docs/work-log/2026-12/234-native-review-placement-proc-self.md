# native review の配置の確認: プロセス自身のマウント情報の読み方

- Issue: [#234](https://github.com/rectaris/temp_project/issues/234)
- プルリクエスト: [#235](https://github.com/rectaris/temp_project/pull/235)
- 完了日: 2026-12-26
- 結果: 一部完了（理由2は設計の判断として残件）
- 記録の種別: 通常

## 決めたこと

- 配置の確認が通らない理由のうち、プロセス自身のマウント情報の読み方（理由1）は、読みたい対象が変わらないため、そのまま直す。
  出典は、所有者の決定（2026-12-26、「配置の確認を直す変更を別の作業として行い、試行は開いたままにする」）と、Issue #234 の進め方の記述である。
- 理由2（ファイルの装置番号とマウント情報の装置番号の一致と、対象とするファイルシステムの種類）は、この変更では決めない。
  別名の経路を見つける証明の組み立てに関わるため、設計の判断として材料をそろえ、所有者の判断へ戻す。

## 変更の概要

- `scripts/project_workflow/parent_authority.py` の `mount_view()` が開く先を、`/proc/<プロセス番号>/mountinfo` から `/proc/self/mountinfo` へ変えた。
  あわせて `PhysicalView.descriptor()` が開く先を、`/proc/<プロセス番号>/fdinfo/<番号>` から `/proc/self/fdinfo/<番号>` へ変えた。
  どちらも、読む対象は常に実行しているプロセス自身の情報であり、指す先は変わらない。
  取りまとめ役の隔離環境の中では、プロセス自身の番号の項目が `/proc` に存在せず、ファイルが無いというエラーで失敗していた。
  `/proc/self` はその環境でも読める。
- 生成元側の対応ファイル（`template/.project-agent-workflow/scripts/parent_authority.py`）へも同じ変更を入れた。
- テストを1件足した（`test_mount_view_and_descriptor_read_self_proc_entries`）。
  プロセス番号に `/proc` の項目が無い状態を再現し、マウント情報の読み取りと、ファイル記述子からのマウント番号の取得が、結果を変えずに行えることを確かめる。
- テストの配分表（tests/validation-tools-assignment.json）へ、このテストを登録した。

## 検証結果

- 行った検証（コマンド）:
  - `python3 -m unittest tests.validation_tools.parent_authority.ParentAuthorityTest.test_mount_view_and_descriptor_read_self_proc_entries` ほか、記述子まわりの既存テスト3件
  - `python3 -m unittest tests.validation_tools.parent_authority`（クラス全体、57件）
  - `python3 scripts/check-copier-template.py`
  - `python3 tests/validation-tools-shard.py --check-only shard-3`
  - この VM での実物確認（複製と宛先を実在の配置で `external_destination` に渡す探査）
- 結果:
  - 追加したテストと、対象を絞った既存テスト3件は合格した。
  - クラス全体では、この VM の環境に起因する失敗が36件あった。
    変更前の状態でも同じ36件が同じ形で失敗することを、変更を取り除いて実物で確かめた。
    原因は、この VM の `/tmp` に tmpfs のマウントが2段に重なっていること（「relevant attachment is stacked or shadowed」で拒否される）で、今回の変更とは関係がない。
    クラス全体の合否は CI で確定する。
  - そろい方の検査と、配分表の照合は合格した。
  - 実物確認では、プロセス番号の項目が無い条件でもマウント情報が読めるようになった。
    一方で、配置の確認そのものは、この VM では引き続き `descriptor mount and snapshot identity differ` で拒否される（理由2が残っているため）。
- 確認した版: このプルリクエストの先頭コミット
- CI: （プルリクエストの CI リンクを記入する）
- 行っていない検証と、その理由:
  - 必須検証2件（scripts/lint-project-workflow.sh と tests/smoke.sh）の全体実行は、この VM では実行環境の事前確認が通らないため行っていない。全体の確認は CI で行う。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: 配置の確認がマウント情報とファイル記述子の情報を読む方法。
  読み取る内容と、判定の条件は変えていない。
- 戻す方法: このプルリクエストを revert する。

## 残件

- 理由2（装置番号の一致とファイルシステムの種類）は、設計の判断として所有者へ戻す。
  判断が決まれば、配置の確認がこの VM でも通るようになる見込みで、その後に試行（Issue #225）の段階4を再開する。
- `scripts/pr-review-repair.py` の `mount_disjoint` にも同じ形の確認がある。
  今回の変更の対象には含めていない。
  判断が決まった後に、そちらへの反映を別に扱う。
