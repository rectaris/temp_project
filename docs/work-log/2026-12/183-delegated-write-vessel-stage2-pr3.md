# 書き込み委任の受け皿 段階2 PR3: 仕様と規則を実装にそろえる

- Issue: [#183](https://github.com/rectaris/temp_project/issues/183)
- プルリクエスト: [#223](https://github.com/rectaris/temp_project/pull/223)
- 完了日: 2026-12-24
- 結果: 完了（段階2の3件のうち3件目。土台は PR #222）

## 変更内容

段階2 PR 1（#221）と PR 2（#222）で入れた仕組みに合わせ、仕様と規則を追記した。
実装の動きは変えていない。

- `docs/agent/SPEC_EXECUTION_STATE.md` へ、方針 `necessity-2` と実行の記録の形 schema 9 の節を足した。
方針の読み取りの決まり、古い記録の照合の読み分け、開始の記録に固定する内容、イベントと状態の分け方、試行の予約と回復、採用の順序を書いた。
- `docs/agent/SPEC_WORK_LOG.md` へ、試行の受け入れ記録の節を足した。
置き場所（`docs/agent/delegated-write-trials/<issue-number>-<slug>.json`）、中身、完了記録との関係を書いた。
- `references/orchestration.md` の委任規則へ、試行の入口、権威の範囲の決め方、試行の枠の予約、VPS の受け渡し、試行の終了の規則を足した。
既存の委任規則の歯止めは変えていない。
- 反例確認の対象のうち、今の段階で確認できる2点をテストへ足した。
別の候補の証拠（前の候補の受け渡し記録）を修正後の候補へ流用できないこと。
進行中の試行がある間に、別の承認で試行を開始できないこと。

## 理由

仕組みだけが先にあり、仕様と規則の記述が無い状態では、後の段階（反例確認、採用、最初の試行）で判断の根拠が実装の読み取りだけになる。
設計で決めた内容を、仕様と規則の側にも同じ内容で残す必要がある。

## 検証

- 追加したテスト2件は合格した。
- `git diff --check` は合格した。
- 必須検証2件は、この VM では隔離実行の事前確認が通らないため手元で実行できず、全件の判定は CI に委ねる。

## 影響範囲

- 仕様と規則の文書（`docs/agent/SPEC_EXECUTION_STATE.md`、`docs/agent/SPEC_WORK_LOG.md`、`references/orchestration.md`）と、検証ツールのテスト。
実装の動きは変えていない。

## 残件

- 段階3（オフラインの反例確認）の合格条件の確定と実施。
反例確認の残りの対象（VPS のやり直しの上限、コミット直前の差し替え、旧記録の読み取りの全体、計画でない経路からの公開の通し）は、段階3で扱う。
- 方針の `necessity-2` への切り替えは、段階4の採用で行う。

## レビュー指摘への対応

- 試行の方針の写し: ルート側の3つの追加（`references/orchestration.md` の試行の規則、`docs/agent/SPEC_EXECUTION_STATE.md` の necessity-2 と schema 9 の節、`docs/agent/SPEC_WORK_LOG.md` の受け入れ記録の節）を、生成側の対応する仕様へ写した。生成側では実行状態の方針は `template/.project-agent-workflow/docs/agent/SPEC_ORCHESTRATION.md` に置かれるため、試行の規則と実行状態の節はそこへ入れ、受け入れ記録の節は `template/.project-agent-workflow/docs/agent/SPEC_WORK_LOG.md` へ入れた。相互参照は生成側の置き場所に合わせて調整した。
- 公開の処理（PR 2 の変更への指摘4件）: `scripts/manage-task-worktrees.py` の `canonical_serial_publication` を組み替えた。計画でないタスクの経路ではコントローラの検証（necessity_verify_control）を呼ばないようにし、現在の採用コントローラでも通常の直接公開が失敗しないようにした。試行の登録簿は、共有ロックを取り、読み取りから公開の完了まで保持するようにした（登録簿が空の場合も含む）。閉じた試行がある場合の確認は、公開するコミットがその試行の受け入れ済みコミットと一致する場合だけに限定し、関係ない通常タスクは止まらないようにした。template 側の対応ファイルにも同じ変更を入れた。

## 関連 Issue

- #183（役割ごとの4軸測定。この作業のテーマ）
- #14（backend の昇格判断）

## PR

- #223
