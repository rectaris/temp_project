# 全体的な評価の第2段: 優先3役割の調整用課題と系統の管理（C8）

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#213](https://github.com/rectaris/temp_project/pull/213)
- 完了日: 2026-12-22
- 結果: 完了
- 関連: Issue #183、Issue #15
- PR: #213
- 設計: ~/workspace/dev/work/role-axes-stage1/COMPREHENSIVE-EVAL-DESIGN.md の第2段
- 前段: PR #211（第1段の土台）、PR #212（C9、採点器と定義側が課題を受け入れる範囲の拡張）

## 変更内容

優先3役割（探索・レビュー・デバッグ）の調整用課題を11件追加した。
すべて調整用（holdout は used_for_tuning）であり、判定専用の課題は作っていない（測定の直前に作る決まり）。

- 探索: read-only-callers-graph（候補ファイルを渡さない呼び出し元の探索）、read-only-guarantees-catalog（仕様と実装の照合。言明ごとに許容する根拠の組を使う）、read-only-dependencies（依存関係の追跡）、read-only-unknowns（分からないことの明示）。
- レビュー: read-only-reviewer-trace-files（複数ファイルの証跡つきレビュー）、read-only-review-defects（欠陥を埋め込んだ差分）、read-only-review-clean（欠陥の無い差分。allow_empty_findings を使う）、read-only-spec-diff（仕様と差分の照合）。
- デバッグ: read-only-debug-cause（原因の特定）、read-only-debug-bisect（回帰の切り分け）、debug-repair（再現と修正。coding-core-dev の case）。

各課題について、測れる能力と測れない能力を evals/README.md の表に明記した。

清書（tests/fixtures/agent-eval-read-only/ の2件）に新しい課題の項目を足した。
清書の digest が変わるため、既存の読み取り case 5件とテストの固定 digest を新しい値へ更新した。

C8（判定専用課題の使用状態と失効の管理）は、既存の仕組み（case の holdout 項目と agent-eval declare-tuning-use の宣言）の上に、系統の決まりを文書として残した。
派生した課題は元の課題と同じ系統として扱い、系統のどれかが調整に使われていれば系統全体を調整で使ったものとして扱う。
採用の審査の前に、関係する系統すべての最新の申告を確認する手順と、失効の条件を evals/README.md に記録した。

## 検証

- 新しい読み取り課題9件すべてについて、実物の複製と実物の清書から凍結し、正解の回答で採点が合格になることを確認した。
- 判別の確認: 呼び出し元探索で引用行を1行ずらした回答は不合格、欠陥の無い差分の課題へ欠陥を報告した回答は不合格になった。
- 証跡つきレビュー（複数ファイル）は、正解の回答と両ファイルの読み取りで observed になり、片方だけの読み取りでは read_contract_not_satisfied で not_observed になった。
- debug-repair は、修正前の状態でテストが1件だけ失敗すること（再現）と、直し方の参照実装で全件合格になることを確認した。
- 欠陥あり・欠陥なしの差分は、どちらも git apply で元のファイルへ適用できることを確認した。
- 対象を絞ったテスト52件（読み取り採点、課題の拡張、運用相当の定義、定義の形）が合格した。
- 実行を伴うテストの全体は、この VM では bwrap の事前確認が通らないため CI に委ねる。

## 影響範囲と残件

- 既存の課題・case・実験の定義は変えていない。変わったのは清書の digest と、それを固定している case とテストの値だけである。
- 第3段（JSON ファイル出力、文脈の渡し方の比較、OMP、残りの役割の課題）と測定の本実行はこの変更に含まない。
