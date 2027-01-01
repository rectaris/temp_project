# 定義の組み替え 段階1 PR-4: 方針を読む他の場所を共通の判定へ寄せる

- Issue: [#301](https://github.com/rectaris/temp_project/issues/301)
- 完了日: 2027-01-01
- 記録の種別: 通常

## 決めたこと

- PR-4 は2つに分けず、1つの PR で行う。
  理由は、触るファイルは大きいものの、方針の値を直接書き込んでいる場所は限られており、実際の差分が小さく収まったためである。
  分ける基準として見たのは差分の大きさであり、ファイルの行数ではない。
- `scripts/project_workflow/worktree_guard.py` には変更を加えない。
  このファイルは固定対象に入っておらず、開発側と配布側の一致が検査される。
  恒常の実行（schema 10）の記録を読む必要は、呼び出し側である `scripts/manage-task-worktrees.py` で扱えたため、委任管理だけの判定をこのファイルへ足す必要は無かった。
  固定対象を増やす変更も行わない。
- native review の実行（`native_review_execution.py`）への schema 10 の実行の振り分け（申し込み、セッション、記録）は、この PR には含めない。
  この PR で行うのは、入力の準備（`native_review_inputs.py`）に schema 10 の分岐を足すことと、実行側が記録へ結び付いた実行の形を使うことである。
  恒常の実行の振り分けは、段階5（最初の恒常の委任の実行）の準備で扱う。
  恒常の実行の状態がこの振り分けへ来た場合は、番号つき計画の経路へ落ちて計画の項目で失敗するのではなく、専用のエラーメッセージで止まる形にした。
- 作業ツリーの管理にある、引き継ぎ先の計画の本文に `implementation_mode: parent_direct` の行を求める確認は、そのまま残す。
  これは方針の判定ではなく、schema 8 の計画の本文の形そのものの確認であるためである（実行管理の中心も、番号つき計画の開始ではこの形だけを受け付ける）。

## 変更の概要

- PR レビューの修復（`scripts/project_workflow/pr_review_repair.py`）
  - 受け付けの判定 `_accept_policy` が、世代の名前と `parent_direct` を直接書き込んで比べる形をやめた。
  - 代わりに、実行管理の中心の共通の判定（方針の形の確認 `necessity_policy_shape` と、許可の判定 `necessity_policy_permissions`）へ問い合わせ、親が直接行う形の開始を許可する方針だけを通す。
  - 記録の schema の番号も、中心の定数と比べる形にした。
  - 対象が schema 8 の過去の記録だけであることは変えていない。
  - マージ確認の CI で、生成されたプロジェクトを対象にしたテストが不合格になったため、予備の判定を足した。
    修復の道具は対象プロジェクト側の中心を読み込むが、生成されたプロジェクトの中心は固定された v1.12.0 の内容であり、共通の判定（`necessity_policy_shape` と `necessity_policy_permissions`）を持たない。
    そのため、属性の不在で経路が止まっていた。
    所有者の決定（2027-01-01、選択肢1）により、共通の判定を持たない中心については、共通化の前に使っていた直接の判定（schema 8 の形と、`parent_direct` の直接の比較と、方針の世代が necessity-1 か necessity-2 であること）へ戻す予備を置いた。
    予備が効くのは、中心が共通の判定の関数を持たない場合だけである。
    共通の判定がある場合は、新しい形のままである。
    方針のバイト列そのものの結び付き（digest と、コミット済みのバイト列との比較）は、どちらの分岐でも従来どおり確かめる。
- native review の入力（`scripts/project_workflow/native_review_inputs.py`）
  - schema 10 の記録が来た場合の分岐を足した。
    専用の読み取り `standing_read_state` で、管理記録の中の位置との一致の確認を含めて読み直し、元の実行に結び付いた方針と現在の方針の違いは共通の照合 `published_policy` で確かめる。
  - レビューの条件は、対象の実行記録と候補から取る。
    候補の差分の digest と書き込み範囲を対象とし、レビューの同一性を表す値は実行記録の `implementation_mode` から取る形にした（schema 8 側も、直接書き込まれた `parent_direct` をやめた）。
  - 準備 `_prepare_standing` を足した。
    パケットは、恒常のレビューの受け取りが結び付ける項目（実行の識別、候補の試行の識別、候補の差分の digest、レビュー担当のセッションの digest）で作り、診断の場合は診断の結び付きを共通の定義 `standing_diagnosis_basis_digest` から取る。
  - テストを1件足した（tests/validation_tools/native_review_inputs.py の `test_standing_prepare_packet_binds_the_standing_candidate`）。
    あわせて、シャード割り当て表（tests/validation-tools-assignment.json）へ登録した。
- native review の実行（`scripts/project_workflow/native_review_execution.py`）
  - 記録のときに実行管理の中心へ渡す `--implementation-mode` の値を、直接書き込まれた `parent_direct` から、対象の実行記録の `implementation_mode` へ変えた。
- フック（`.project-agent-workflow/hooks/pre_tool_hardening_gate.py`。`.codex/hooks/pre_tool_hardening_gate.py` はこのファイルへの橋渡しであり、変更は不要だった）
  - 採用コミットが方針ファイルに書かれていない場合の判定から、世代の名前の列挙をやめた。
  - 代わりに、公開された実行管理の中心が持つ共通の形の確認へ、採用の欄を未設定の値で埋めた方針を渡して問い合わせる。
    どの世代でも、認められた形の方針が採用を欠く場合は従来どおり拒否する。
  - 採用コミットが無い場合の扱いそのものは変えていない。
    共通の判定を持たない古い中心については、従来の世代の列挙をその中心自身の予備として残した。
  - レビュー指摘への対応で、形の確認に失敗したことを、方針を従来形として扱う理由にしない形へ直した。
    世代を名乗る方針は、その世代名が公開された中心の持つ世代名と一致すれば、他の欄が壊れていても prospective な方針として拒否する。
    形の確認の失敗は、名乗った世代による拒否を取り消さない。
- 作業ツリーの管理（`scripts/manage-task-worktrees.py`）
  - 世代の直接の判定を、共通の判定へ問い合わせる補助（`_policy_generation`）へ寄せた。
    試行より前の形の公開の判定と、採用を欠く方針の判定が使う。
    この2か所は中心を読み込む前に置かれているため、形の確認が通らない値（古い最小の値を含む）は、宣言された世代の文字列で判定し、最終的な判断は中心の経路へ残す。
  - レビュー指摘への対応で、この補助が隣の物理コアを実行して世代を得る形を取り除いた。
    物理コアは、採用した Git のバイト列と一致することを確認する前は実行しない。
    形の確認が認める方針では、確認が返す世代は宣言された `policy_version` と必ず一致し、認めない方針はもともと宣言された文字列で判定していたため、実行しなくても判定の結果は変わらない。
  - 公開の判定で、結び付いた実行が恒常の実行（schema 10）の場合は、専用の読み取り `standing_read_state` で読む分岐を足した。
    予約と受け入れコミットの確認は、試行と恒常で同じ管理記録を使うため、既存の扱いをそのまま使う。
  - 完了の確認で実行管理の中心へ渡す `implementation_mode` を、対象の実行記録の値へ変えた。

## 確認の結果

- 対象を絞った確認を行い、全体の確認は PR の CI に任せた。
  - 新しいテスト1件（schema 10 の準備のパケット）が合格した。
  - 近くの既存テストが合格した。
    試行の準備のパケットのテスト2件、試行の振り分けと回収のテスト1件、作業ツリーの公開のテスト4件、フックのファイル編集のテスト3件。
  - 対象ファイル5件の Python の lint（scripts/lint-python.py を、この複製の .venv で実行）が合格した。
    フックのファイルは lint の対象範囲の外であるため、文法の確認（py_compile）で確かめた。
  - シャードの照合（tests/validation-tools-shard.py の --check-only）が合格した。
  - scripts/check-copier-template.py が合格した。
  - git diff --check が合格した。
- レビュー指摘への対応の後にも、対象を絞った確認を行った。
  - 試行より前の形の公開のテスト3件が合格した。
  - scripts/check-copier-template.py が合格した。
  - 変更した2ファイルの文法の確認（py_compile）が合格した。
- CI の不合格への対応（予備の判定の追加）の後にも、対象を絞った確認を行った。
  - 判定の部分だけを切り分けた確認で、開発側の中心（共通の判定あり）と固定された v1.12.0 の中心（共通の判定なし）の両方について、境界の6件（necessity-1 と necessity-2 の受け付け、schema の番号の不一致、実行の形の不一致、未知の世代、方針側の実行の形の不一致）が、受け付けと拒否で一致することを確かめた。
    この確認では、末尾の Git の読み取りだけを実物の Git へ差し替えた。
    この実行環境の Git（2.43）は `--no-lazy-fetch` に対応しておらず、修復の読み取りの経路をそのままでは実行できないためである。
  - 生成されたプロジェクトを対象にしたテストそのもの（`NecessityExecutionTest.test_generated_pr_candidate_mapping_preserves_source_and_formal_history`）は、この実行環境では最後まで実行できなかった。
    理由は、材料の用意の段階で、この実行環境の Git の包み（hatch-git）が、材料が置く Git の設定（フィルターや外部ドライバなど）を退けてしまうためであり、変更の前後で同じ形になることを、近くの既存テスト3件の変更前と変更後の実行で確かめた（どちらも不合格7件とエラー2件で、内容は環境に起因するもの）。
    このテストの最終の確認は、PR の CI に任せる。
  - 対象ファイル1件の Python の lint、scripts/check-copier-template.py、git diff --check が合格した。
- `PrReviewIntakeTest.test_formal_candidate_verification_requires_canonical_acceptance_and_fresh_head` は不合格だった。
  変更前の状態でも同じ形で不合格になることを確かめた。
  原因は、この複製のファイルの所有者と権限の状態を、修復の道具が安全でないと判定することであり、この変更とは関係しない既存の失敗である。
  全体の確認は PR の CI に任せる。

## この変更に含めないこと

- 配布側（template/）のファイルには触っていない。
  固定対象の10ファイルは配布側を変更していない。
- `scripts/project_workflow/worktree_guard.py` には触っていない（上の「決めたこと」を参照）。
- 方針ファイル（docs/agent/delegation-policy.json）の値は変えていない。
- 完了記録の索引（docs/work-log/index.md）は触らない。
  索引は生成して別途まとめて更新する決まりであるため。
- native review の実行への schema 10 の振り分けは含めない（上の「決めたこと」を参照）。
