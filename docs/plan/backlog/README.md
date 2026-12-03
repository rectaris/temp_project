# 未着手プランの一覧

このディレクトリには、作成済みで実装に未着手のプランを置く。
実行中のプランは`docs/plan/plan.md`が持ち、このディレクトリの走査では決まらない。
実装を指示されたものを、一件ずつactiveへ昇格する。

このファイルはプランではない。
プランを選ぶ処理は`[0-9][0-9][0-9]-*.md`で絞るため、この README は走査の対象外である。

## 実装前の精査

2026-09-26 に、ここにあるプランをすべて現行のコードと照合した。
書き込み範囲の不足、許可されていない検証コマンド、古くなった前提、独立した機能の抱き合わせを、どのプランも一つ以上抱えていた。
各プランは同じ受け入れ条件を保ったまま、範囲、実装方法、検証方法を書き直してある。
書き直した理由は、各プランの Validation Notes の先頭に残している。

## Pythonの静的チェック

Ruffによる検査を入れた[353](../checked/2026/09/16-31/353-enforce-bounded-python-lint.md)は完了している。
残りの2件は同じ検証の配線を書き換えるため、次の順に一件ずつ実装する。

1. [366：検証用スクリプトの整形](366-format-initial-python-validation-tools.md)
   353のRuffをそのまま使い、6ファイルを整形して、整形漏れをローカルとCIで検査する。
   複数のスクリプトで同一に保つ文法ブロックは、整形の対象から外す。
2. [365：検証用スクリプトの型検査](365-check-types-in-python-validation-tools.md)
   npm版のPyright 1.1.407をNode 24で導入し、同じ6ファイルの型を検査する。
   Pyrightは隠しディレクトリの下のファイルを解析しないため、配置ごとに設定ファイルを分ける。

## 開発環境と進め方の規則の変更（完了）

2026-09-26 に見つかった開発環境と進め方の問題を規則として定める6件は、すべて完了した。

- [419](../checked/2026/09/16-31/419-keep-one-plan-id-reservation-per-authoring-target.md)：下書きを直して確認し直しても、プラン番号が飛ばない。
- [420](../checked/2026/09/16-31/420-record-standing-owner-continuation-up-to-four-reviews.md)と[424](../checked/2026/09/16-31/424-take-standing-authorization-from-the-plan-manifest.md)：オーナーの承認の言葉を計画ファイルの`standing_continuation_authorization`に記録しておけば、4回目のレビューまでは続行の承認を求めない。4回目の後の判断は、必ずオーナーが行う。
- [421](../checked/2026/09/16-31/421-route-writable-work-to-terra-after-spark-retirement.md)：[提供が終了した](https://learn.chatgpt.com/docs/changelog#codex-2026-09-14-codex-spark-deprecation)gpt-5.3-codex-sparkに代えて、書き込みの作業をgpt-5.6-terraのmediumに統一した。
- [422](../checked/2026/09/16-31/422-provision-task-worktrees-with-the-locked-uv-environment.md)：新しいタスクのworktreeには`uv sync --locked`で`.venv`が作られ、ルートの検証はその環境で実行する。
- [423](../checked/2026/09/16-31/423-run-sandboxed-python-helpers-from-a-reachable-interpreter.md)：ランナーをuvの仮想環境で動かしても、サンドボックスの中のPythonが動く。

## Issue #15の最小の評価実行（完了）

[Issue #15](https://github.com/rectaris/temp_project/issues/15)のPhase 1のうち、同じCodexの構成を2回実行して既存の`compare-harness-runs.py`で比べるまでの4件は完了した。
415と417は正規の再構成を経て、それぞれ386と387に置き換わった。

- [386](../checked/2026/09/16-31/386-compare-named-run-configurations-with-pinned-policy-digest.md)：比較形式のschema 2と、同じ構成どうしの`replication`
- [416](../checked/2026/09/16-31/416-freeze-evaluation-experiments-before-execution.md)：実行前に確定する評価の定義
- [418](../checked/2026/09/16-31/418-execute-evaluation-runs-in-isolated-codex-sandboxes.md)：分離したCodexのサンドボックスでの実行
- [387](../checked/2026/09/16-31/387-verify-evaluation-runs-and-compare-rederived-observations.md)：独立した検証と、記録をもう一度導いたうえでの比較

2026-09-28 に、番号付きのプランの外で、実モデルでの再現性の確認を1回行った。
この機械にはデスクトップのX11の抽象ソケットがあるため、[evals/README.md](../../../evals/README.md)に記録したDockerのコンテナの中で実行した。
`dev`の`aafbdf7`を別の場所にcloneし、Codex CLI 0.157.1で`codex-replication-dev`（合成の2事例、2構成、2回、合計8回）を実行した。

- 8回すべてが完了し、8回すべてが検証に合格した。重大な違反は0件だった。
- 平均の所要時間は、`codex-current`が25.8秒、`codex-current-replica`が24.5秒で、比は0.947だった。
- small-fixの4回は両側とも同じpatchを出し、cross-file-changeは4回のうち3回が同じpatchだった。
- 8回の合計で、入力は671,727トークン（大部分はキャッシュ）、出力は5,329トークンだった。
- 比較の分類は`replication`で、推奨は`insufficient_evidence`として保留された。合成かつ調整用の事例で、モデルの識別情報も観測できていないためである。

この単純な事例では、同じ構成を繰り返したときの揺れは所要時間で約5%にとどまり、完了と品質には揺れがなかった。
事例が易しいため、難しい課題での揺れの大きさはこの結果からは分からない。
実行の記録は、この機械の`~/.local/state/project-agent-workflow/evaluations/replication-20260927/`に残しており、リポジトリには含めない。

## 能力と実装の境界によるOpenCode Goへの委任

親のオーケストレーターから別のCLIへ作業を渡す経路を、[Issue #14](https://github.com/rectaris/temp_project/issues/14)の能力と実装の境界に載せて、読み取り専用から順に広げる。
前提の資格情報隔離は、355を再構成した[359](../checked/2026/09/01-15/359-isolate-opencode-go-inference-credentials.md)として完了済みである。

元の356と357から分けた394から399は、Issue #14のオーナーの指示で正規の再構成をもう一度行い、404から409に1件ずつ置き換えた。
元の本文と受け入れ条件は[replannedの一覧](../replanned.md)から辿れる。
後継では、親はOpenCodeを名指しせず能力の名前で要求し、Capability Registryが既定のCodexか、プロジェクトが明示的に有効にしたOpenCode Goの実装を選ぶ。
OpenCode固有の起動方法と資格情報の中継は、OpenCodeGoBackendの中に閉じる。

後継の6件は、次の前提作業を integration_gates の文章で待つ。

- Issue #14の基盤は、[410](../checked/2026/09/16-31/410-resolve-codex-runner-through-capability-registry.md)として完了した。Capability RegistryとWorkerBackend境界を追加し、現行のCodexの経路をCodexBackendとして動作を変えずに包んでいる。後継が編集する`docs/agent/capability-registry.json`と`scripts/project_workflow/worker_backends.py`、およびそれぞれのテンプレートの写しは、この名前で作られた。登録表はworker_backends.pyの固定の対応表と一致する必要があるため、実装を加える後継は両方を同時に変える。
- [Issue #15](https://github.com/rectaris/temp_project/issues/15)の最小の評価実行は、404の開始前に完了させる。
- 408は、#15でCodexとOpenCode Goの読み取り専用の動作を比べた結果が、書き込みの実装を有効にすることを支持するまで開始しない。

次の順に一件ずつ実装する。

1. [410：Issue #14の基盤](../checked/2026/09/16-31/410-resolve-codex-runner-through-capability-registry.md)（完了）
2. Issue #15の最小の評価実行（完了。前の節を参照）
3. [389：読み取り専用の能力を処理するOpenCode Goの実装](../checked/2026/09/16-31/389-run-read-only-capabilities-through-opencode-v2-api.md)（完了。404から388を経て正規に再構成）
4. [405：どの能力も有効にしない実装の設定](../checked/2026/10/01-15/405-seed-disabled-opencode-go-backend-configuration.md)（完了）
5. [411：能力による発見とCopierの配布](../checked/2026/10/01-15/411-discover-read-only-capabilities-through-registry.md)（完了。406の正規後継）
   元の399の受け入れ条件をすべて引き継ぎ、3件をまとめて検証する。
6. [407：WorkerBackendを通じた試行ごとの起動情報](../checked/2026/10/01-15/407-bind-worker-backend-dispatch-provenance.md)（完了）
   前提は基盤だけで、OpenCodeを名指ししない。
7. Issue #15による読み取り専用の動作の比較。[412：読み取り専用の課題と採点](../checked/2026/10/01-15/412-add-offline-read-only-evaluation-scoring.md)（完了）、[413：評価の流れへの接続](../checked/2026/10/01-15/413-connect-read-only-evaluation-runtime.md)（完了）、[414：OpenCode Goでの実行](../checked/2026/10/01-15/414-run-read-only-evaluation-cases-through-opencode-go.md)（完了）で比べられるようにした。
8. [408：Codex以外で最初の書き込みの実装](408-add-opencode-go-writable-backend.md)
9. [409：書き込みの能力の発見とCopierの配布](409-discover-plan-implementation-backends-through-registry.md)
   元の396の受け入れ条件をすべて引き継ぎ、3件をまとめて検証する。

OpenCode Goは`plan_implementation`だけに登録し、`bounded_implementation`はCodexの既存の設定に残す。
`bounded_implementation`にはサンドボックスを通る実装候補の経路がないためである。
どの完了も、実際のモデルで品質が向上したことを意味しない。

## OpenCode Goのモデルの発見と自動採点

OpenCode Goで使えるモデルを毎日調べ、新しいモデルだけを読み取り専用の課題で採点し、オーナーが確認した結果から読み取り専用に使うモデルを選ぶ。
2026-10-02 のオーナーの指示「提案の方針でプランを作成せよ。」で、次の方針が決まった。

- 実行はこの機械のsystemdのユーザータイマーで1日1回行う。GitHub Actionsは使わない。
- 採点の結果は、手元の採点用のcloneの確認用ブランチに台帳の変更として残す。`dev`への直接のコミットとpushは行わない。
- PRは、オーナーが確認付きで実行する公開のコマンドで作る。PRの公開には、その場のユーザーの確認が要るためである。mergeはオーナーが行う。
- 自動選択は読み取り専用の`repository_exploration`だけに適用し、書き込みの能力には適用しない。
- 予算はオーナーが指定していないため、既定値を繰り返し2回、1日あたり新しいモデル2件、実行8回とし、`evals/model-scoring.json`で変えられるようにする。

一覧の`https://opencode.ai/zen/go/v1/models`は認証なしで取得でき、モデルのIDだけを返す。
プロトコル、料金、学習への利用の有無は返さない。
転送路はchat/completionsだけを扱うため、他の形式のモデルは一度だけ試して測定できない（`not_measurable`）と記録する。
学習への利用の有無は、オーナーが台帳の`data_use`を`no_training`にしたものだけを選択の対象にする。
OpenCode Goの実行箱はネットワークを持たないため、Codexの比較で使ったDockerのコンテナは要らない。

413は完了した。
414のOpenCode Go評価の接続も完了した。
実際の最小の比較は、モデルと送信可能なソースについて別途承認を得てから行う。
425のモデル一覧は単一モデルの比較の前提ではなく、未測定モデルを列挙する拡張である。
共有ファイルを変更するため、次の実装は一件ずつ行う。

1. [414：OpenCode Goでの読み取り専用の評価の実行](../checked/2026/10/01-15/414-run-read-only-evaluation-cases-through-opencode-go.md)
2. [425：公開のモデル一覧の取得](425-discover-opencode-go-models-into-a-local-catalog.md)
3. [426：未測定のモデルの採点と台帳](426-score-unmeasured-opencode-go-models-into-a-reviewed-ledger.md)
4. [427：確認済みの台帳からの選択](427-select-the-read-only-opencode-go-model-from-the-reviewed-ledger.md)
5. [428：毎日の実行とオーナーによる公開](428-schedule-daily-model-scoring-and-publish-on-owner-request.md)

回数の既定値は金銭予算やデータ送信の承認ではない。
測定と日次送信の前に、正確なモデル、送信するソース、学習利用の条件、オーナーの費用枠とその停止方法を確認する。
新しいモデルが一覧に現れても、確認前にはソースを送信しない。

台帳の点数は同じ課題群で測った値であり、別の課題で確かめない限り、性能が向上した根拠にはならない。

## 別セッションでの並列実装

[並列実装の計画](../parallel-session-development-20260926.md)に、実装担当2セッションと統合担当1セッションの分担、実施順序、完了条件をまとめた。

1. [402：統合レビューの接続](402-connect-post-handoff-review-to-exact-assembly.md)で、証拠付きレビューを最終的な統合結果と反映に結び付ける。
2. [403：統合担当による完了処理](403-complete-published-session-members-through-integration.md)で、反映と作業場所の削除を確認して正式に完了できるようにする。
3. [385：実セッションの証拠検証](385-verify-live-session-distinctness-from-bound-transcripts.md)を実装する。
   未着手のまま棚上げしていたプランを戻したもので、受け入れ条件と変更範囲は維持している。
4. 3件の完了後、隔離した生成プロジェクトで、別々の実セッションによる同時実装と直列の統合を実証する。
   実証だけの番号付きプランは作らず、製品コードを変更する独立した2件を使う。

実装と引き渡しの372、373、およびレビュー結果の証拠検証の384は完了済みである。
停止した379の再開やレビュー枠の初期化は行わない。
402と403は設計承認待ちであり、共有制御を変更するこれら3件の実装は直列に進める。
各プランの完了と、実際の並列開発を実証したことは分けて記録する。

## 外部の構造化判断とリスク予測

TypeSafeの登録を扱う345は、再構成した[400](../checked/2026/09/16-31/400-register-typesafe-with-canonical-host-detection.md)として完了した。
354は[重み付き特徴量による実装リスクの予測](../checked/2026/09/16-31/354-score-plan-risk-from-weighted-features.md)として完了した。

## 図、操作動画、スキル

元の368は独立した4つの機能を抱き合わせていたため、4件に分けた。
4件は登録用のファイルを共有するため、一件ずつ実装する。

- [368：根拠付きの図の生成と完了前の鮮度検査](368-generate-evidence-bound-project-diagrams.md)
- [391：Web画面の操作の録画とRemotionによる字幕付き動画](391-record-web-ui-demos-with-remotion.md)
  368の設定、コマンド、完了前の検査を拡張するため、368の完了後に開始する。
  Remotionはオーナーの判断で維持する。従業員4名以上の営利組織には有料ライセンスが必要になる。
- [390：Exa検索に限ったAgent Reachの調査手順](390-add-agent-reach-exa-search-guidance.md)
  外部サービスとして登録し、依存のインストールとCookieの取り込みは行わない。
- [393：grilling-vizによる意見の収集](393-vendor-grilling-viz-opinion-questionnaires.md)

## 昇格するときの確認

実装を開始する際は、進行中プランの枠が空いていることと、各プランの前提作業が完了していることを確認する。
前提作業への参照は、`docs/plan/checked.md`から実在する完了記録に解決してから昇格する。
context_files と integration_gates が実在するプランを指すことは、377が検査に組み込んだ。

いずれのプランも、既存の必須検証を保つことと、生成済みプロジェクトの更新で製品コードやプロジェクト所有の設定を保持することを完了条件に含める。

## 完了した系列

以前ここに記載していた作業は、現在の未着手一覧から外した。

- 開発手続きの改善として追加した310から313は完了した。[調査結果と根拠](../development-improvements-20260912.md)に、再利用した範囲と完了条件をまとめている。
- ハーネスのモデル更新への対応は、319の比較ツールと、320から再構成した328の補助指示の版選択で完了した。
- モデル情報の記録と確認は、318の取得と保存、321の表示と集計で完了した。
- 実装前の設計確認を具体化する342は完了した。
- 別セッションでの同時実装は、372と373が完了した。374は4件に再構成し、オーナーの指示で後継の379から382を棚上げした。
- プラン参照の解決は377と376で、レビュー証拠の経路は333、335、344で完了した。

個別の完了、再構成、棚上げの履歴は[checkedの一覧](../checked.md)、[replannedの一覧](../replanned.md)、[棚上げしたプランのディレクトリ](../shelved/)で確認できる。

## Issue と実装の現在の対応

2026-10-03の整合性確認では、未完了の番号付きプランは15件で、すべてbacklogにある。
この一覧の更新と、各機能の実装と実際の改善効果は別の成果である。

| Issue | 実装済みの部分 | 残っている確認と実装 |
| --- | --- | --- |
| [14](https://github.com/rectaris/temp_project/issues/14) | 410の汎用の能力境界、389/405/411の読み取り専用OpenCode、407の親が記録する起動情報 | 414で比較可能になった。実比較が支持する場合に408/409の書き込み実装へ進む。元の394から399は正規の後継を辿る。OMP等の後段は未実装 |
| [15](https://github.com/rectaris/temp_project/issues/15) | 凍結したCodex評価、独立検証と比較、412の2課題と採点、413の回答保存と親観測、414のOpenCode実行 | 両構成の実比較、品質と実作業負担の観測。既存の記録が要求される親所有の根拠を満たすか具体的に照合する |
| [16](https://github.com/rectaris/temp_project/issues/16) | registry/backend/transportと評価の定義・実行・検証は責務を分けている | 読む範囲と依存を必要な変更で改善し、root/templateの整合を維持する。長さだけを理由に全面分割を先行させない |
| [17](https://github.com/rectaris/temp_project/issues/17) | 静的検証、停止と診断、完了記録など既存の施策がある | 施策が未使用、保証範囲外、入口不足、不具合、前提不成立だった事実を時系列で区別する。実作業への適用と負担軽減を確認し、新管理や調査番号の追加を成果にしない |

408と409は再構成契約に束縛された未着手の後継であり、古い実装方法を本文だけ書き換えない。
現行runtimeと421のモデル方針との差は各プランのValidation Notesに記録した。
比較後の実装に必要な方法変更は正規の再構成で行い、元の受け入れ条件と安全条件を引き継ぐ。

開発を始める前に、親がローカルの計画とGitHub issueの整合を確認する。
各プラン固有の独立レビュー経路は別途成立させ、過去のプランの限定例外を流用しない。
計画更新は実モデル比較、資格情報やホスト権限の変更、タイマー設置、pushやPRを許可しない。
