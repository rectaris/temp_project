# work-log へ「確認した版」と「判断の出典」を追加（Issue #108、段階3）

- Issue: [#108](https://github.com/rectaris/temp_project/issues/108)
- プルリクエスト: [#160](https://github.com/rectaris/temp_project/pull/160)
- 完了日: 2026-12-16
- 結果: 完了（段階3のみ）
- 記録の種別: 通常

## 決めたこと

- temp_project 側の変更を実施する。
  出典: [所有者] 2026-12-16 に実施チャットで「temp_project側も実施する（推奨どおり）」を選択した（判断点 D1）。
  この決定は、[Tier 記録コメント](https://github.com/rectaris/temp_project/issues/108#issuecomment-7760769152)にも出典つきで記録した。
- この作業は Tier 1（light ではない）とする。
  出典: [親] 配布される SPEC とひな形の中身が変わるため、light 条件4を狭く読まない、という選定である。
  選定の項目一式は上記の Tier 記録コメントに置いた。
- このプルリクエストには、Issue #108 を閉じる参照（closing reference）を付けない。
  出典: [親] Issue #108 を閉じるかどうかは、実施結果を所有者へ示してから判断を仰ぐためである。
  範囲の作り替えは [範囲の記録コメント](https://github.com/rectaris/temp_project/issues/108#issuecomment-7760624170) にある。

## 変更の概要

- `docs/work-log/TEMPLATE.md` と `template/docs/work-log/TEMPLATE.md` の「検証結果」へ「確認した版」の行を足し、「決めたこと」の案内へ、判断ごとに出典を書くことを足した。
- `docs/agent/SPEC_WORK_LOG.md` と `template/.project-agent-workflow/docs/agent/SPEC_WORK_LOG.md` の Completion Record 節へ、完了記録が含む項目として「確認した版」と「判断ごとの出典」を足した。
- この記録自体を、新しい欄を先行適用して書いた。

## 検証結果

- 行った検証（コマンド）:
  - `python3 scripts/check-copier-template.py`
  - `python3 scripts/check-root-agent-policy.py`
  - `python3 scripts/check-text-hygiene.py`
  - `git diff --check`
- 結果: 上記の対象を絞った検証は全て合格した。
  新しい複製ではファイルモードが 660/770 になる環境側の現象で、最初に `check-copier-template.py` が pre-commit フックのモードで落ちた。
  git の索引どおりにモードを戻したところ、差分は出ず、再実行で合格した。
- 確認した版: 第1コミット `a25741d6c6d9dae4ce71535230fdf2ad950c9be9` の作業ツリーで上記の検証を行った。
  この記録へのプルリクエスト番号の書き足し（第2コミット）後の先頭コミットは、プルリクエスト [#160](https://github.com/rectaris/temp_project/pull/160) で確認できる。
- CI: フルスイートはプルリクエストの CI に委任している。
- 行っていない検証と、その理由: ローカルでのフルスイート実行は行っていない。
  対象を絞った検証をローカルで行い、全体はプルリクエストの CI で確認する進め方のためである。

## 影響と、問題が起きたときに戻す方法

- 影響を受ける範囲: work-log のひな形と仕様の文面のみである。
  実行コードへの影響はない。
  ひな形と仕様は生成先へ配布されるため、配布先では次回リリースの取り込み後に新しい欄が使えるようになる。
- 戻す方法: マージ前であれば、このプルリクエストを閉じることで取り下げられる。
  マージ後に問題が見つかった場合は、修正のプルリクエストで文面を戻す。

## 残件

- Issue #108 の段階2（委任側の証拠欄）と段階4（両型での検証、結果の記録、クローズ判断）は、このプルリクエストの範囲外である。
  段階4で、この記録から確認した版と判断の出典をたどれることを受け入れ条件として確認する。
