# 全体的な評価の第1段: 物差しの土台（読み取り枠文・運用相当の受理・内訳と時刻の記録）

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#211](https://github.com/rectaris/temp_project/pull/211)
- 完了日: 2026-12-22
- 結果: 完了
## 変更内容

全体的な評価の設計（作業記録 `COMPREHENSIVE-EVAL-DESIGN.md`、2026-12-22 に方針と判断点 J1〜J5 が確定）の第1段として、物差しの土台を入れた。

- C1: 読み取り用の枠文 `evals/prompts/task-frame-read-only-v1.md` を追加した。実運用の組み立て（`opencode_go_backend.py` の `request_prompt` と `worker_backends.py` の `ANSWER_INSTRUCTIONS`）に寄せ、役割の文、読み取りだけの道具の制限、回答形式の指示を1つの枠文にした。既存の `task-frame-v1.md` はファイルを編集する前提の文で、読み取り課題では役割と道具の制限が実運用とずれていた。なお評価の組み立て（`build_prompt`）は指示ファイルを課題文より前に置くため、回答形式の指示は課題文より前に来る。この置き方は実運用（タスク文の後に置く）と完全には一致しないため、ここに明記して残す。
- C2: 読み取り case の schema 4 を足した。必須の項目 `answer_acceptance`（`strict` または `operational`）を持つ。schema 2・3 は従来どおりで `strict` として扱い、凍結した case の記録には常に `answer_acceptance` が残る。reviewer-trace の課題に schema 4 は無い。検証側は凍結した case の値を採点へ渡す。
- C4: 運用相当（`operational`）では、実運用の受け取り側（`worker_backends.parse_answer`）と同じ規則で、回答全体を囲むフェンスがちょうど1つだけなら内側のバイト列で採点する。取り除いたことは採点結果の `answer_acceptance`（mode、accepted、fence_removed）に記録する。`strict` の結果は同じバイト列に対して従来どおり再現できる。
- C5: 採点結果の `content_diagnosis` に項目別の内訳（`detail`）を足した。findings と unknowns について、期待の件数、一致した件数、欠けた項目、余分な項目、根拠が誤っていた項目の識別子を記録する。正式な合格の決め方は変えていない（判断点 J1 のとおり、部分点は診断のまま）。
- C6 の前半: 検証記録に `timing` を足した。実行記録の開始（`execution_started_at`）、親が結果を受け取った時刻（`result_received_at`、実行記録の終了）、検証記録自身の開始と終了（`validation_started_at`、`validation_finished_at`）の4つの境界を、それぞれの記録から写して残す。壁時計の値から所要時間は導かない。読み取りと書き込みの両方の検証記録の照合で、timing が各記録と一致することを確認する。
- 確認用の定義を足した。運用相当の case 2件（`read-only-callers-operational`、`read-only-guarantees-operational`、制限時間300秒）、構成2件（基準と候補の運用相当版。差分は枠文だけ）、実験1件（`role-axes-measurement-operational-foundation-dev`、各1回）。この実験は物差しの土台の確認用であり、採用の測定ではない。
- テストを足した。採点の運用相当の受理と内訳（6件）、schema 4 の定義の受け付けと拒否（4件）、偽の CLI で運用相当の流れを通す確認（1件）。`evals/README.md` に定義と記録の形を記載した。

## 理由

2026-12-21 の測り直しで、OpenCode Go の候補が完了した実行はすべてフェンス付きの回答で、評価の正式な合格判定（生の回答を読む）では不合格になった。一方で実運用の受け取り側はフェンスを自動で取り除くため、評価の物差しと実運用の受け取り方がずれていた。採用判定を運用相当の測定を主にする方針（2026-12-22 確定）を実装するには、受け取り方を case の定義として宣言でき、取り除いたことが証拠に残り、項目別の内訳と時刻の境界が記録に残る土台が先に要る。

第1段の開始条件として、正式な合格の定義、時間の数え方の境界、段階4b・段階5への接続は、作業計画（`TEMP_PROJECT-PLAN.md` の 2026-12-22 追補）に先に固定した。過去の判定と記録は書き換えていない。

## 検証

- 新しい実験の resolve が合格し、凍結した記録に `answer_acceptance: operational`、制限時間300秒、新しい枠文が入ることを確認した。注意として、この変更で凍結した実験記録のバイト列が変わるため、以前に resolve した実験は新しい実験 ID で resolve し直す必要がある（このリポジトリの従来の進め方どおり）。
- 対象を絞ったテスト: 採点22件、定義（schema 4）4件、その他の関連クラス（定義の形、resolve、境界、複製実験、実行記録、harvest、proxy）合計71件が合格した。
- 実行を伴うテスト37件と、今回足した通しの確認1件は、この VM では `bwrap: Can't mount proc on /newroot/proc: Operation not permitted` で不合格になる。変更前の土台でも同じ形で不合格になることを個別に確認済みであり、この変更が原因ではない。全件の判定は CI に委ねる。
- `scripts/check-copier-template.py` は合格した（この複製では hook ファイルのモードが記録とずれていたため、記録に合わせて直したうえで確認した。内容の変更はない）。`git diff --check` は合格した。Python の lint（Ruff）はこの VM に入っていないため CI で確認する。

## 影響範囲

- 読み取り採点（`agent_eval_read_only.py`）、case の定義（`agent_eval_definitions.py`）、検証記録（`agent_eval_verification.py`）と、それぞれの生成側のファイル。元になるファイルと生成側は同じ変更でそろえた。
- 既存の case、構成、実験の定義は変更していない。既存の採点結果の再現性は、`strict` のまま保たれる。
- 凍結した実験記録のバイト列が変わる（上の注意のとおり）。

## 残件

- 運用相当の流れを通した確認（フェンス付きの回答が検証と比べ方まで通ること）は、CI の `OperationalRuntimeTest` で判定する。この VM では bwrap が通らないため、実物の確認は CI と、後の測定（VPS）で行う。
- 第2段以降（新規課題、C8・C9、C3）は行っていない。

## 関連 Issue

- #183（役割ごとの4軸測定。この作業のテーマ）
- #15（測定の土台）

## PR

- #211
