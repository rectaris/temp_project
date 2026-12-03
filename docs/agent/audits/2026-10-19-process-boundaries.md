# 起動・子プロセス・Git・外部サービスの利用箇所

## この記録の範囲と現在地

対象は `temp_project` と生成テンプレート。別プロジェクトの更新、無関係なホームディレクトリの探索、remote push、PR・Issue操作、課金、アカウント変更は対象にしていない。

調査基準は受入れ済みPlan467の製品版 `a3a3ec156a8a710ee7215b994806a4efb8b7b2ab`。fixture修復、保守方針、Plan468の公開を含む開始点は `1508886fbc18b25a7bc32b44f5a5d34f5f8afe12`。Plan468は製品 `5340837`・完了反映 `56a069d`、コミット済みsourceのfixture補修は `3cfa411`、Plan469は製品 `2132f4b`・完了反映 `9b38375`、Plan470は製品 `860857b`・完了反映 `1be54b8` としてローカル反映済み。

保持したGit調査から公開したPlan471は、製品 `df8df54`・完了反映 `146d0f4` として受入れ・反映・task撤去済み。前提となるPlan472は製品 `1a08f2b`・完了反映 `3471b26`、Plan473は製品 `7a8777e`・完了反映 `8b79b58` として完了した。既存機能や過去の受入れを再実装しない。

Plan474は製品 `b70fed2`・完了反映 `9fb5601` として受入れ・ローカル反映・task撤去済み。root/templateのコピーと更新の判別を扱う単位であり、Git transportや他callerの完了には広げない。次の独立単位Plan475は `0a9239c` で実装計画を公開した。root専用baseline verifierの全五箇所のGit読取りだけを扱い、受入れ・反映はその完了記録と私的な原本で照合する。

元のPlan467実行、current-work、journal、reviewer registry、採用pinを変更していない。元実行の既知の累積観測はreview43、request49、correction35、diagnosis3、reconstruction2。未知の過去消費は未知のまま保持する。補助調査の返答は親が重要なsourceと照合する。過去の汎用helperの返答を、指定native profileやproviderの実行証明、正式receiptにはしていない。今回の実native起動と追加source assessmentは当該taskの原本で別に保持し、過去成果の保証へ転用しない。

### 判定の読み方

同じファイルでも、起動、環境、Git、認証、終了処理の判定は異なる。

| 表記 | 判定 | 意味 |
|---|---|---|
| S | 必要な保証を満たす | 記載した処理・性質についてのみ。ファイル全体や全hostの安全宣言ではない |
| N | 同等の対策が必要 | 根拠のある不足。改修完了まで残件とする |
| D | 用途が異なるため維持 | 認証、書込み、通常の製品検証、長時間監督などの意味を維持する。不要な環境継承まで正当化しない |
| U | まだ判断できない | 対象外・安全・検査不要にはしない。適用判断に不足する事実を併記する |
| C468 | Plan468で改修 | 対象範囲は受入れ・ローカル反映済み。運用採用や他の利用先の保証には広げない |
| C469 | Plan469で改修 | 対象範囲は受入れ・ローカル反映済み。native metadata照合の結果を他の利用先や運用採用へ広げない |
| C470 | Plan470で改修 | 対象範囲は受入れ・ローカル反映済み。CI対象照合の保証を他の利用先や実providerへ広げない |
| C471 | Plan471で改修・受入れ済みのreader | authorityと質問集合のimmutable Gitだけ。実CLI、独立レビュー、focused/full、製品・完了反映の証拠を保持。他のcallerや運用採用の保証にはしない |
| C475 | Plan475の限定改修 | root専用baseline verifierのmain-root・origin・ref・committed answers読取りだけ。長いverifier、triage、startupや他callerの保証ではなく、受入れ・反映は完了記録で確認する |

以下の略記は正確な物理配置を表す。

- `R/` = `scripts/`
- `W/` = `scripts/project_workflow/`
- `T/` = `template/.project-agent-workflow/scripts/`
- `RH/` = `.project-agent-workflow/hooks/`
- `TH/` = `template/.project-agent-workflow/hooks/`
- `V/` = `.codex/skills/verify-copier-update/scripts/`
- `TV/` = `template/.project-agent-workflow/skills/verify-copier-update/scripts/`

`R/name ↔ T/name`、`W/name ↔ T/name` は両方を調べた対象。通常の配布先は `.project-agent-workflow/scripts/name`。同名でもrootとtemplateの意図的な差は残す。root専用と記したものに架空のtemplate対応物を追加しない。

## 1. Plan467の保証とPlan468の変更

| 利用箇所・実際の経路 | 判定と根拠 |
|---|---|
| `R/check-publication-preflight.py ↔ T/check-publication-preflight.py` → 隣接するpublication共通module | S：入口で隔離Python、package footprint、一意な配置、symlink、通常ファイル、上限と安定したsourceを確認してから実行する。rootのディレクトリ名を配置判定に使わない。入口検査は共通moduleへ移さない |
| publication `main --goal local` | S：Git、認証、provider、使い捨て適用へ進む前に返る。ローカル完成にGitHubの新しい必須条件を加えない |
| publication `_git_env/_git/_base_blob/_apply` | S：信頼するGit、暗黙fetch禁止、置換・設定・optional lockの抑制、immutable object読取り、外部diff/textconvを使わない比較。適用は非repositoryの使い捨て環境。live index/refへの適用ではない |
| publication `_run` | N→C468：成功時にleaderを先に回収して、閉じたstdioを持つ同groupの子孫を残せた。`process_runtime.capture` へ移し、各stream・期限・stderr digestを維持してgroup終了をleader回収より先にした |
| publication `_support` とcustody childのmodule読込み | N：入口の強いsource検査は、importlibや既存cacheを使う全support読込みへ自動伝播しない。local goalの早期returnを維持して後続の起動改修で扱う |
| publication GitHub client | S/D：認可済みreadごとのpolicy確認、既存account、正確なref/object/PR、page完全性、再読取りと元のcapture照合を維持する。`HOME/GH_CONFIG_DIR/XDG_CONFIG_HOME/GH_TOKEN/GITHUB_TOKEN` と既存proxy設定は用途のある選択済みcontext。ローカル環境で一律に置換しない。成功は公開許可ではない |
| `W/native_review_execution.py ↔ T/native_review_execution.py` のresolver・policy child | N→C468：正確な `sys.executable -I -S -B`、認証不要の環境、有限captureへ移行。実際のmetadata/inference用account環境とは分離 |
| 同module `_configured_route` の取得・解放 | N→C468：Popen後のselector作成・登録の失敗もcleanup内へ入れた。元のaccount/runtime binding、RPC、no-model-turn、signal復元を維持。RPCの応答照合は次節の別残件 |
| `R/run-read-only-worker.py ↔ T/run-read-only-worker.py` の `policy_authorizer` | N→C468は起動・終了処理と有限capture。従来もchildの環境は最小で、認証環境の再実装ではない。実際のprocess backendが作るcallbackのcwd、30秒とboolean拒否を維持する。主スレッド以外でもglobal signal handlerを設置しない。native resolutionの早期returnはこのcallbackを起動しない |
| `R/check-external-service-policy.py` → template-owned checker | N→C468：旧TypeSafe-onlyの除去では他provider情報を引き継いだ。狭いlocal環境と隔離childへ移行。旧builder/prefixとmock forwarding、実装名・process APIの固定検査を削除。TypeSafeの実際のpolicy・拒否規則は維持。root固有bridgeであり、生成側checkerは直接のleaf |
| `R/validate-copier-update.py ↔ T/validate-copier-update.py` のv2 policy確認 | N→C468：own distributionの共通処理を使い、認証不要の隔離checkerへ。更新先のcodeを補修して試験を通す経路は作らない。Git読取りは別残件 |
| `T/validate-changes.py` の既知のpolicy check | N→C468：通常・JSON・earlyの全実行枝で、当該の定数commandだけをown Pythonへ解決する。選択一覧は元のcommand、実行結果argvは実際のcommand。root selectorにはこのpolicy選択がない。他の製品検証を一律に無認証化しない |
| `R/lint-python.py ↔ T/lint-python.py` | N→C468はchild環境・有限照会。S/Dはown interpreterのRuff選択、0.15.7、固定設定、no-cache、safe F541 fix、通常scanのstreaming。通常scanに64KiB/60秒の新しい上限を加えない。guard childだけ既存のenforcement/session 3変数を保持する |
| `R/lint-project-workflow.sh` のpolicy check | C468：選択済みPythonを使う当該childを `env -i` と `-I -S -B` で起動。他のtest/toolchain起動を改修済みとは扱わない |
| `W/process_runtime.py ↔ T/process_runtime.py` | 新規の狭い処理。明示環境、stream別上限、期限、未回収leaderの所有確認、group終了後の回収。任意の認証選択・権限付与・状態台帳は持たない。groupを離れた子孫は保証しない |

### 実際に確認した初回の経路

私的な実行原本はtask-bound artifactとして保存し、managed publish時の退避対象にする。ここでは原本の代わりになるreceiptを作らない。

- own task `.venv` の実Pythonから、実root policy CLIをGit・認証toolのないPATHで実行し、exit0を観測した。渡したcanaryは全て非秘密。
- 実root Ruff CLIのsafe fix経路で、実worktree guardとpinned Ruffを通し、exit0と対象sourceのbytes不変を観測した。
- 再現済みのpublication成功時漏れを、同じ30秒の子孫・閉じたstdioの場面でrootとflatの両方から確認した。SIGKILL完了の観測に最大1秒だけ待ち、両方でleader exit0、子孫非生存、fixture自身による回収、終了signal9を観測した。
- 最初のprobeの `actual_provider_calls: 0` は計測値ではなく意図を表す定数だった。原本を変更せず解釈訂正を保存した。外部call数を実測した証拠には使わない。

`waitid(WNOWAIT)` のない環境では新しいowned captureは子を起動する前に利用不可を返す。Ruffの既存standalone direct-process profileは維持する。実測hostはLinux。この記録を他hostの動作証明にしない。host全体の機能保証や任意の同一userによる置換耐性を追加したわけではない。

初回のclass限定診断では、新しい実consumerと既存Ruffの27件が成功した。これは宣言したfocused/full検証ではない。freshと使い捨てupdateは実Copierとinstalled CLIを使い、更新先のファイルを手で補修していない。

`opencode_go_helpers.py` の既存native resolution用copy listは変更しない。実際の経路はauthorizer作成より前に返るため、新runtimeを配布する必要がない。既存のroot/flat CLI classは追加の診断対象にし、early選択はruntime/worker変更にも対応付ける。profileの解決だけでbackendやproviderが実行されたことにはしない。

## 2. 終了処理・環境で残る製品側の全呼出し系統

以下はDの意味を保ちながらNの不足を改修する対象。共有helperを変えるだけで直接呼出しまで済んだことにはしない。

| 実際の呼出し元・helper | 判定・残す意味・必要な対応 |
|---|---|
| `R/run-sandboxed-plan-worker.py ↔ T/…` の `run_subprocess/run_bounded_subprocess` | N：既定env継承、reader取得前のcleanup不足、wait/poll後のgroup終了。D：combined出力予算、正式validationの無上限streaming、custom worker/inferenceの長時間監督を区別する |
| 同runnerのNode/npm version、自立性確認、Bubblewrap probe | N：auth不要のhost childと有限capture。D：選択済みNode/npm tree、private runtime PATH。system Nodeへの置換はしない |
| 同runnerのcollection、worker、validationのhost Bubblewrap起動 | N：outerに非Gitの全環境を渡している。S/D：innerのclearenv、scratch HOME/cache、browser snapshot、明示worker-env、必要なstaged CODEX_HOME。outerとinnerを別に扱う |
| 同runner → controllerのcheck/start、selftest init、直接apply類 | N：helper外の無制限・全環境childもある。D：checkと状態変更、private index/object、最終applyの権限は同じではない |
| `W/agent_eval_execution.py` のbounded helper | N：reap前後とreader失敗時の所有・終了。S/D：version照会のPATHだけのouter env、無認証scratch account、networkless sandbox、stdout超過は中断・stderr超過はdrain。root専用 |
| `W/agent_eval_verification.py` のcomparison | N：比較だけなのに全環境・無制限capture。S/D：verifierの既存scratch/networkless環境、case別timeout、再構成candidateをagentが変更したGit configから分離する設計。root専用 |
| `W/opencode_go_backend.py ↔ T/…` のprobe/client | N：取得失敗・poll/reap後のgroup処理。S/D：probeの最小outer env、scratch設定、別のtruncation/cancel/nonce/history protocol。認証が必要なserve/request用secret relayを削除しない |
| `R/manage-plan-worktrees.py ↔ T/…` のUV cache query | N：無認証のlocation照会を独立させ有限出力・group処理へ。D：default user cacheを返す意味。選択Linux uvでHOME/XDG_CACHE_HOMEの挙動は観測済み。scratch cacheへ勝手に変えない |
| 同managerのUV sync/check | N：所有中のwait/cleanupが必要な範囲を確認。D：600秒、通常のUV設定・必要なregistry/build/toolchain認証、明示cache、syncとresume `--check`、retry commandの等価性。既にBaseExceptionを捕捉するため再実装しない |
| `R/orca-coordinator.py ↔ T/…` のtransport | N/U：versionとconnected status/show/createを分け、後者の必要contextを確定する。既存CLI選択は正しい。実installed CLI docsで `ORCA_PAIRING_CODE/ORCA_ENVIRONMENT` がconnection入力と分かったが値は調べていない。任意のprovider情報を保持する根拠にはならない |
| 同Orca → adapter、`R/run-parallel-plans.py ↔ T/…` の4種類のchild | N：finite authority/retirementと長いworker/provisioningを分ける。D：terminalの持続、handoff、group/session、workerへの正規認証。transportの15秒をworker全体へ適用しない |
| `T/lint-plan-docs.py` → restructure verify、root checker → owner-boundary projection | N：auth不要のfinite local Python。D：既存のhistory/parser/validation authority |
| `T/check-harness-profile.py` → comparison | N：auth不要の明示file比較。D：凍結した入力/digestと採用判定 |
| `T/template-feedback.py` → guard | N：auth不要のguard childとroot lookup。D：OS-account-owned state、session/enforcement、拒否後に書かない振舞い。root entryもこの実装へ届く |
| `RH/agent_log_event.py ↔ TH/…` → transcript importer | N：全環境、20秒のdirect-childだけの監督。D：明示source/run-id、local log書込み、best-effort。明示run-idがあるchildへfallback用環境を丸ごと渡さない |
| `RH/semantic_guard_advisory.py ↔ TH/…` → current-work/referent pending | N：全環境、無制限captureの枝。D：advisoryと復元の意味。早い成功で受入れや停止解除をしない |
| `RH/stop_review_gate.py ↔ TH/…` → outstanding/completion | N：bare Python/shell、全環境、direct timeout。D：Stop/advisoryのnonblocking性。未知を退役済みにしない |
| `R/check-copier-template.py` のhook parity child | N：fixture run-id以外の実環境は不要。D：一時log出力・選択済みPython。root専用 |
| `R/restructure-plan.py ↔ T/…` のprospective verify | N：disposable overlayの認証不要child。D：意図したclone/overlay/verification、元履歴とinvariant境界 |
| `R/snapshot-validation-witness-provenance.py` のguardian起動 | N：失敗した取得のteardownと不要env。D：valid ready後は最大1時間存続する正規guardian。10秒のready期限とdetach/socket/capability/consumeを維持。root専用 |
| `R/adopt-to-namespaced-layout.py` のrecopyとhook wiring | N：local wiringをauth不要childとして分離。D/U：Copier recopyは通常toolchain、trust/force、必要なsource認証が別用途。forceを通常updateへ広げない |
| `R/verify-downstream-baselines.py` のverifierとtriage | N：frontend startupとfinite triageの不要env。D：長い互換検証、own依存、PyYAML/fallback。root専用 |
| `V/verify-copier-update.py ↔ TV/…` のRecorder children | S：私的HOME/TMPと明示env。N/D：file checkerの有限captureと任意の製品validation/Copierの長い処理を分ける。既存の私的検証契約を通常製品validationへ強制しない |
| `R/plan_validation_commands.py ↔ T/…` と汎用selector実行枝 | D：宣言済みPython/pytest/UV/npmや製品検証の正常なtoolchain、設定、cache、必要な認証を保持。allowlistに載ることは無認証の証明ではない。既知のfinite内部検査だけを個別に分ける |
| adoption生成bridge、`T/plan_validation_commands.py` の互換exec | D：汎用commandのprocess replacement。全用途へ一律query上限・環境除去を入れない。実際の最終commandで分類する |

## 3. Gitの実際の呼出し元

metadata/object読取り、worktreeの正規化比較、意図した書込み、単なる診断を分ける。`--no-ext-diff --no-textconv` やprivate indexだけではclean/process filter、fsmonitor、nested Git、暗黙fetch、index refreshを全て防げない。raw-state比較は保持の証拠であり、Gitの意味に沿った比較結果の代用品ではない。

| 実際の利用先 | 判定と用途 |
|---|---|
| `W/worktree_guard.py ↔ T/…` とそれをaliasするmanager、authoring、restructure、controller | N：bare Git・非Git認証環境・有限監督。既存のGIT変数除去、no-lazy-fetch、設定・置換・lock・hook/fsmonitor抑制は既にあるので作り直さない。helperには正規writerもあり、全callをimmutableにしない |
| `W/parent_authority.py ↔ T/…` → member snapshots・native accepted profile | N→C471：信頼するsystem Gitと認証不要環境、暗黙fetch・置換・global/system設定の抑制、既存owned captureへ移した。60秒・各stream 32 MiBを維持。metadata/object専用なので無関係なworktree filterを一律拒否しない |
| `R/plan-execution-state.py ↔ T/…` | N：helper、直接ancestry/HEAD/plan/origin照会、immutable pair diff、live target/scope diffを全て対象にする。live比較は正規化やfilterの意味を勝手に変えない |
| `W/native_review_inputs.py ↔ T/…` | Nはexecutable/offline環境。S/Dは既存のexecutor/gitlink拒否、literal driver名を含む全read-set検査、optional-lock抑制、target identity。既存対策を消して環境helperだけにしない |
| `W/repair_validation.py ↔ T/…` | controller経由のNを引き継ぐ。既存のprivate evidence、frozen patch/index/custody、明示lock/diff抑制を維持 |
| `R/parallel-plan-state.py ↔ T/…` | N：helper外の直接Git、status、target ref、committed blobも含む。既定のexec-path/CA継承を無認証readerの根拠にしない |
| `R/restructure-plan.py ↔ T/…` | N：history/tree/blob証明とstatus/index、直接照会を分ける。disposable clone/overlayはDのwriter |
| `T/planlib.py` のhistory evidence | N：metadata/object読取り。rootに同名実装はない。新しい全repository filter拒否は不要 |
| `W/worker_backends.py ↔ T/…` のtracked input、read-only workerのroot lookup | Sは狭い環境・fsmonitor抑制・literal index queryなど、確認済みの個別性質だけ。少なくとも両側のtracked inputはPIPE捕捉にbyte上限とowned group回収がなくN。60秒のtimeoutだけで有限capture済みとはしない。object/worktree全般へ保証を広げない |
| `R/verify-parallel-plan-sessions.py ↔ T/…` | N：offline provenance、immutable patch再構成。既存digestの意味は維持 |
| `R/build-plan-question-set.py` | N→C471：root専用offline historyと直接ancestryを同じimmutable queryへ移した。metadata/stderr 64 MiB、入力準備込み300秒で超過を部分成功にしない。blobは先にsizeを読み、既存oversized除外と本文のsize由来予算を分ける。架空の生成側CLIは追加していない |
| `R/validate-copier-update.py ↔ T/…` | Git executable・環境・captureはNのまま。Plan474が扱うのは通常更新と明示コピーの判別、root確認後のownership省略防止。unmerged/deletion/ownership/profile/clean-startの意味とGitの正規化結果を維持し、判別の改修をtransport全体の保証にしない |
| `R/snapshot-validation-witness-provenance.py` | N：元sourceのclean/recovery読取り、逐次stream読取りの「bounded」helper。guardianの意図したwriter/supervisionは別 |
| `R/verify-downstream-baselines.py` の全五箇所のGit | N→C475：既存のimmutable captureへ移し、trusted Git、認証不要の環境、offline・置換・global/system設定の抑制、各query60秒・stdout4MiB・stderr64KiBを適用。linked main-root、origin照合、一度解決したcommitとanswers、既存のstage別拒否を維持。capture異常はsetup拒否またはbaselineごとのenvironment blockにし、別の読取りへ切り替えない。root専用 |
| adoptionの歴史読取り | N：immutable metadata/objectとdestination worktreeの区別。root専用 |
| `V/verify-copier-update.py ↔ TV/…` のoriginal snapshot/tag selector | N：executable/offline環境と直接tag照会。S/D：既存のclean/process/gitlink事前拒否、raw tracked/ignored/index/ref保持、明示的なdisposable clone/commit/update |
| root/generated change selector、`T/security-static-check.py`、`R/check-text-hygiene.py` | Nは不要env/trusted executable。Dは通常diff/status/whitespace診断。診断を新しい必須filter拒否へ変更しない。`hash-object` に `-w` がないempty-tree計算をobject書込みと誤認しない |
| `R/check-copier-template.py` と `R/check-root-agent-policy.py` のcommitted evidence照会 | N：root専用immutable reader。別にあるselftestのGit init/add/commitはD |
| Orca lookup、feedback guard discovery、human-report HEAD | Nは狭いmetadata lookup。Dはunavailable/advisory、通常transport選択。新しいrepository全体の拒否条件を加えない |
| completion/workflow-statusのstatus、embedded Python | Nは呼出し環境。Dは通常診断でありno-effect保証ではない。filter/indexの影響を未対応のまま安全扱いしない |
| `R/check-external-service-policy.py` の `check-ref-format` | N：syntax-onlyのauth不要Git。C468のPython child改修とは別。Gitの実際のref意味は維持 |
| manager create/publish/retire、parallel adapter、retire-merged-worktrees | D：worktree add/remove/repair、stage/write-tree、CAS ref更新、ff-only、branch削除。N：trusted環境、nested submodule dirtiness検査。親所有reference-transaction hookを無効化せず、そのembedded Gitも対象にする |
| sandbox runnerのhost source/private index/object/alternate、直接apply | N/D：host clean filterはprivate indexだけでは防げない。正規のprivate Git上書き、source reconciliation、最終apply権限を保持。sandbox内collectionとは別 |
| evaluationのbyte再構成fixture | S/D：親所有bare repository、fast-import、private indexとdisposable applyを保つ。選択Git/PATHのNだけを別に解消。agentが変更したconfigを再利用しない |
| test・shell fixtureのGit | 次節の全producerを対象。init/add/commit/tag/local fetch/checkoutは必要なD。実sourceの読取りはN。故意のfake Git/filter/hook注入を削除しない |

### 親が実行して確定した追加の不具合

- guard `require_task_worktree` はroot照会失敗を捕捉してunenforcedへ返せる。使い捨てのcanonical-origin repositoryとexit128のfake Gitで、`PROJECT_AGENT_WORKFLOW_REQUIRE_TASK_WORKTREE=1` でもCLI exit0・`enforced:false` と不要canaryの到達を観測した。trusted Gitと環境だけでなく、明示enforcement時の失敗保持も最終のpinned-control改修対象。canonical originのない本来の対象外は別に維持する。
- shellの最初のroot lookupが失敗して `return 0` する入口も同じ経路の上流。guard本体だけで完了とはしない。
- これらは非秘密のfixtureによる確認であり、実credential流出や実侵害を観測した記録ではない。

## 4. 起動と共通Pythonの読込み

`-B` は書込み抑制であり、古いpycの選択を排除しない。`resolve()` はsymlink拒否ではない。同じ `__file__` やname-only cacheは安定したsource bytesの証明にならない。一方、guardを二重実行するとprocess-local lockが二重になりdeadlockし得るため、cacheを全部捨てる案も採らない。

| 実際の入口・読込み経路 | 判定と残す意味 |
|---|---|
| read-only worker → backend siblings → transport/worker_backends | N：ディレクトリ名によるroot/flat判定、importlib、同path cache、推移するimports。D：native skill UIのPyYAML、選択済み環境。全体へ `-S` は使わない |
| manager、stale-record retirement → shared guard | N：top-levelとname-only cache、first-existing。D：一つのguardとlock state。managerのrestructure readerも対象 |
| runnerのplanlib/guard/parser/backends/group/native module loader、parallel adapter、Orca adapter | N：自分のdistributionと対象repositoryのguardを区別してcanonical sourceを確認。D：target guardと本来のno-guard動作を常に隣接moduleへ置換しない |
| parallel-state → parser/manager、execution-state → worker/group/guard、restructure → guard/parser/control reader | N：名前cache・live bootstrapと推移したsource。D：採用済みclosureとの交差。単なるhelper変更としてpinを迂回しない |
| authoring → guard/parser/scope candidates、template planlib、validation parser → planlib、template plan lint → parser/group | Nはauthority closure。Dは一つのguard、root/templateの意図した配置差、scope-candidatesのadvisory/unknown。依存不足を安全な解析済みにしない |
| `R/parent-authority.py`、`R/member-snapshots.py` とflat counterparts | Sはdirect shellの固定隔離Pythonだけ。Nは明示非隔離Python、entry/ancestor、bounded stable sourceの読込み |
| parent-authority `launch_contract`、member snapshots `fixed_module/expected_manifest`、controller `necessity_published_module` | S/D：accepted bundle/commit、inventory digest、固定parserの検証済みbytesを実行する別の保証。live helperや一般cacheへ置換しない。contractは実行許可を与えない |
| native inputs `source_module/current_inputs` | N：live controllerを最初に実行するbootstrap。D：その後のadopted/published照合。後段の検証では実行済みbootstrapを保護できない |
| rootのharness/feedback/collector/direction/comparison/summary wrapper群、overviewとplan_overview | U/N：通常のtemplate delegationをcanonical-source済みとはしない。D：cwd非依存のparserや既存report/advisoryの意味 |
| manifest/import-transcript wrapper、agent-log-event → template hook bridge | U/N：多段のrunpyとsibling importを実際のproducerまで扱う。D：best-effort logとroot/templateの差 |
| agent-eval entryと `load_tool_module`、score-plan-featuresのquestion-set load | U/N：no-bytecodeだけではstartup/cache sourceを保証しない。D：offline/file-only、選択toolchain、既存module再利用 |
| rootのCopier/policy checker、copier fixture parser chain | D：own locked PyYAMLと維持済みparserを使う。入力shellは解析するdataであり実行しない。内部tool-source loaderのsource保証は別に確認する |
| `T/security_rules.py` → policy reader → report/security/pre-tool consumer | N/U：選択するmanaged scriptsをimports前に確定。D：既存のmissing-policy扱いを勝手に全体fail-closedへ変えない |
| 実hook producer `.codex/hooks.json` とtemplate jinja | N：12個のcommandがmanaged hookを直接呼ぶ。standalone `.codex/hooks/*.py` bridgeだけを直しても保護されない。`copier.yml` は既存hook JSONをskipし、通常taskはmodel-profile更新だけ。versioned hook wiringはv1.1.1向けであり、template変更だけでは既存利用先へ届かない |
| pre-tool → security_rules/tool_command_context → target guard | N：canonical selectionを先に行う。D：対象repositoryのguard、load失敗と本来のno-guardの区別。Stop/logger/advisoryはnonblockingのまま |
| shell、CI、docs、Copier task/migrationのPython producer | Nは必要なstartup隔離。D：Ruffはown環境の `-I`、PyYAML/Copierを使う入口を無条件 `-S` にしない。入口のチェックは最初の共通moduleより前に残す |
| skill scripts | `natural-japanese/scripts/check-japanese-prose.py` はstdlib advisory。`V/verify-copier-update.py` とtriageは通常toolchain/optional YAML。`check-triage-coverage.py` のSourceFileLoaderはresolver sourceを実行し、検査対象verifierはAST data。D/Uとして区別し、rootとgenerated skill配布の両方を対象にする |

その他のordinary startupも棚卸しした。rootの `build-plan-question-set.py`、text/YAML/TOML checker、model-profile/hook-wiring updater、baseline verifier、natural-japanese evaluation、snapshot/adoption/migration、生成側のformat/referent/retire/migrate/structure/search各ツール。追加のdynamic loaderが見つからないことを、外側のproducerや環境が安全という判定には使わない。

## 5. shellの全producer

baselineはroot10 shell、template17 shell、pre-commit2、polyglot header6の計35物理ファイル。

| 利用先 | 判定と必要な保持 |
|---|---|
| root/template `check-agent-completion.sh` | N：inline Python、verifier require、Git status。D：inspection/evidenceの意味 |
| root/template `complete-plan.sh`、`finalize-active-plan.sh`、`shelve-plan.sh` | N：root/guard/verifier/group/referent/inline Python。D：正規のlock、atomic plan/index更新、archive、context rebinding、timezone/date、session/enforcement |
| template `promote-plan.sh`、`create-plan.sh` | N：local authoring/validation child。D：意図したwrite、rollback、TMPDIR。createの9個の明示PLAN_AUTHORING/PLAN_ADMISSION変数はproducerとして保持 |
| template `lint-plan-docs.sh`、`format-plan-docs.sh`、`next-plan-id.sh`、`select-task-context.sh` | N：選択Pythonとlocal helper。D：各query/writeの意味。provider環境は不要 |
| template `workflow-status.sh`、`clean-handoffs.sh` | N：text/JSON双方のchild。D：通常status、dry-run/applyのlocal削除。診断を権限ゲートへ変えない |
| root/template `.githooks/pre-commit` | N：guardとstaged materialization/completion。D：TMPDIR、既存filter無効化、stageの正確な意味。周囲の正規git commitの認証や親hookまで一律に除去しない |
| root `lint-project-workflow.sh`、`lint-github-actions.sh` | N：auth不要のvalidation children。D：own .venv、selected tools、CI/TMPDIR/PYTHONPYCACHEPREFIX/REQUIRE_COPIER、REQUIRE_ACTIONLINT。hooksPath診断の値を取得前に上書きしない |
| root `install-actionlint.sh` | D/U：明示downloadは許されたTLS/proxy等を要し得る。固定1.7.12/SHA検証・extract/versionのlocal childとは分ける。任意のprovider鍵を渡す根拠はない |
| root `init-project-workflow.sh` | D/U：選択Copier、local source copy、trust、明示forceとtasks。通常toolchain/configurationの実要件を先に確定する |
| template `update-from-copier.sh`、`run-copier-update.sh` | Nはlocal pre/post validator。D/Uは認可済みsourceからの通常Copier更新。successful exec後の古いpostcheckは実行されない。認証付きGit/Copierをlocal validatorと同一視しない |
| root/template `context-compress.sh` | Nはlocal excerpt/hash/path/manifest。Dは明示outputとCONTEXT_COMPRESS/HEADROOM_DISABLED設定。Headroomの正確なbackend/version/authはU。unknownを無認証・通信なしにしない |
| template `skillspector-scan.sh` | D/U：既定no-LLMと明示LLMを分離。LLMの正規認証を削除しない。既定flagだけで外部CLI内部のoffline性を証明しない。未導入を新しい必須gateにしない |
| root/template `sync-plan-to-linear.sh` | Nは起動env。D：現在はstdlib local draft/dry-runと未接続時の拒否だけ。未実装のproject adapterに必要なtokenを今のchildへ推定継承しない |
| publication/member-snapshots/parent-authorityのroot/template header6個 | Sは固定 `/usr/bin/python3 -I -S -B`。これはenv除去の証明ではない。各bodyの実要件とproducerを扱い、無関係なown-venv toolへ固定system Pythonを広げない |

## 6. testとfixtureの全利用箇所

baselineの `tests/` 非fixture Python66ファイルを全て棚卸しし、直接launch47、直接launchなし19を区別した。Plan468はprocess runtime domainを1ファイル追加する。temporary repository、fake HOME、fake providerだけでは実credentialやPython/Git設定の継承を防げない。

次表のNは通常のouter test child。故意に注入する非秘密の攻撃環境、fixture writer、loopback、toolchainのDを削除して通してはならない。aggregateだけ、supportだけ、`run_hook`だけの変更では直接の迂回経路が残る。

| 全47 launchファイル | 根拠となる実経路と判定 |
|---|---|
| `prepare-smoke-source.py`、`select-copier-fixture-validator-tests.py` | N：直接Git、clone/stage/commit/tagとJSON/plain test dispatch。D：source readerとdestination writerは別 |
| `test-agent-eval.py`、`test-sandboxed-plan-worker.py` | N：独立wrapper、direct Popen、embedded worker/session、in-process bounded-helper呼出し。D：fake CODEX_HOME/PATH/PYTHON、private object/index、npm offline postinstall hardlink、selected node/venv、cancel/escape/flood |
| `test-plan-execution-state.py`、`test-plan-restructure.py` | N：各class固有CLI、並行Popen、nested session、実shell validation、manager/lifecycleの直接呼出し。D：installed-scripts route、synthetic cloud records、ledgerと履歴保持 |
| `test-copier-adoption.py`、`test-copier-migration.py` | N：Git、migration/provenance children。D：failpoint、Git redirect、Unix socket guardian/recoveryと意図したlocal writer |
| `test-development-direction.py`、`test-harness-comparison.py`、`test-harness-profiles.py`、`test-human-report.py` | N：root/generated CLIのstartup/env、比較FIFO、minimum Python選択。D：必要なPyYAML/selected Python、明示pycache。report URLはdata |
| `test-git-retirement.py`、`test-stale-record-retirement.py` | N：普通のwrapperと直接CLI。D：明示no-lazy解除、fake Git、redirect/lock/fsmonitor/transaction-hook、scan refusal。過去の拒否されたpromisor再現を再送しない |
| `test-natural-japanese.py`、`test-referent-contract.py`、`test-text-hygiene.py` | N：ordinary CLIとdirect hook/relocation。D：advisory、fixture-owned Git変換。本文のprocess-free性とouter startupは別 |
| `test-orca-coordinator.py` | N：fixture Gitとfake monitorのouter env。D：選択済みfake orca、monitor寿命、race、FAKE_ORCA設定。実Orca createを呼ばない |
| `test-template-feedback.py`、`test-template-feedback-collection.py`、`test-template-feedback-pipeline.py` | N：CLI、Git、実local Copierとgenerated child。D：own dependencies、既存policy/report/candidate/decision/directionのbytes保持 |
| `test-verify-copier-update.py` | N：normal run/source read/direct refusal。D：fake Copier/argv、明示的なoriginal ignored-file変更テスト、source/target保持 |
| `opencode_go_helpers.py`、`opencode_go_transport.py` | N：outer Git/Python/Bubblewrap/owner。S/D：inner clearenv、loopback sentinel、pinned real CLIのconformance、hostile binary、credential-file negatives。実provider推論の証拠ではない |
| `validation_tools/changes.py`、`generated.py` | N：Git、selector、completion、formatter/security/legacy、direct clone。D：invalid GIT_DIR、生成・更新の実consumer。C468のroot fixture copyは依存が増えない。template実行は新domainで扱う |
| `validation_tools/external.py`、`native_review_inputs.py` | N：outer CLI/Git/manager/installed-update。D：TypeSafe sentinel、explicit native fake runtime/env。C468は内側のbridgeであり、outer全体を完了扱いしない |
| `validation_tools/feature_scoring.py`、`question_set.py` | N：history helperとdirect probe。D：socket-denial bootstrap、deterministic author/committer date。Python socket拒否は別Gitの通信拒否ではない |
| `validation_tools/member_snapshots.py`、`parent_authority.py` | N：fixture Gitと普通のwrapper。D：launch contractの明示env、startup poison、fixed bundle/snapshot。mount fixture修復は別途受入れ済み |
| `validation_tools/plan.py`、`plan_authoring.py` | N：各local/installed/shell/managerの直接経路。D：Git poisoning、bytecode抑制の故意解除、missing-Copier PATH、selected own interpreter |
| `validation_tools/publication_preflight.py` | S：outer明示非秘密env、fake GitHub、local goalと隔離起動。N：fixture Git自体の暗黙fetch/選択。D：故意の非隔離拒否case。C468でGitHub fixtureだけに新runtimeを配布し、local-goal fixtureに不要依存を足さない |
| `validation_tools/python_lint.py` | Nは残るordinary outer/manager/Git/UV。C468は実Ruff privacy/大きいstreamと新runtime fixture。D：RUFF設定、hostile startup/PATH、通常scan、real own-uv環境。旧globals・private environment builderの固定検査は維持しない |
| `validation_tools/release_skill.py`、`selector_agreement.py`、`smoke_source.py` | N：Git/実emit argv/selector/Python/shell replay。D：tag等のlocal例、明示sibling PYTHONPATH、copy mutation。push例はdataとして検査するだけ |
| `validation_tools/worktrees.py` | N：classごとのwrapper、direct Git/manager/session/crash/retry/lock-holder。D：fake UV/config污染、session ownership、OS-account state。fake HOMEで実account stateが置換されたと扱わない |
| `hooks/support.py`、`context.py`、`gates.py`、`logging.py`、`resource_summary.py`、`semantic.py` | N：run_hookとそれを迂回する全Git/Python/shell。D：Noneで明示unset、log/run/session、HEADROOM_DISABLED、concurrency、file race、installed Copier、skill bytes、pre-commit/filter fixture |
| `copier_fixture_validator/contract.py` | N：validator childのouter env。D：supplied shellは解析dataであり実行しない |

### 直接launchなしの19ファイル

- process-free body：`assert-generated-semantics.py`、`test-agent-model-profiles.py`、`test-copier-fixture.py`、`test-shell-lexical.py`、`test-shell-functions.py`、`test-shell-execution.py`。
- aggregate：`test-validation-tools.py`、`test-hooks.py`、`test-copier-fixture-validator.py`。bodyにPopenがなくてもimport後のdomainは実行する。startupのNは残る。
- loader/support：`validation_tools/support.py`、`copier_fixture_validator/support.py`。前者はprocess環境の共通wrapperではない。
- pure protocol/parser：`validation_tools/native_request_frames.py`、`copier_fixture_validator/{execution,grammar,inventory,placement}.py`。compile/execする選択済みmoduleと、解析対象shell dataを区別する。
- docstringだけ：`validation_tools/__init__.py`、`hooks/__init__.py`、`copier_fixture_validator/__init__.py`。

### shell test全5ファイルとstatic fixture全68ファイル

| 利用先 | 判定と実consumer |
|---|---|
| `tests/lib-copier.sh` | N：ambient Copier/UV。D：own selected tool/dependency preparation。共有helperだけではinstalled wrapperの直呼びまで覆えない |
| `tests/smoke.sh` | N：startup、実source Git before/after、generated CLI、inline Python。D：fixture init/add/commit/checkout/update、実mutation、native no-process resolution、local policy、Linear拒否、HEADROOM_DISABLED |
| `tests/copier-update.sh` | N：outer env、direct source Git、embedded HEAD、hash-objectの2本目、installed wrapper。S/D：既存のbounded fixture path、explicit inventory overlay、sourceからのlocal fetch、fake Git failure lane、guardianのready/release/consume |
| `tests/copier-minimum.sh` | Nはfixture child。D：明示minimum PythonとCopier9.6.0、uvx package取得。全体offlineへ変更してsetupを壊さない |
| `tests/root-plan-lifecycle.sh` | N：outer env、embedded Git/Python、実account証拠への接触。D：private index、local ref、実hook/filter/autocrlf/linked worktree、意図したlifecycle |
| private evidence試験 | N：updateは実OS-account evidence directoryのJSONを列挙する。既存resolver seamでsynthetic account fixtureへ限定する必要がある。HOMEだけを変える案は不十分。既存stateを削除・再作成しない |
| `fixtures/*.answers.yml` 5個、`copier-pairwise.tsv` | D：Copier/smoke/minimum/updateのdata。sourceとして実行しない |
| `fixtures/orchestration/copier-update-source-inventory.txt` | S/D：正確なoverlay対象の既存登録。C468でrootとflatのruntimeを追加。二番目のinventoryを作らない |
| orchestration worker/receipt/failure/review/restructure/staged JSONとprotocol、paired-artifacts20個 | D：既存consumerが読むscenarioとsynthetic record。指示文・command欄だけでprovider実行や権限としない。故意のhostile write・escapeはdataとして保持 |
| plan-authoring、agent-eval、feature-scoring、question-set、routing、harness、natural-japanese、git-retirement、mcp/browser/write-for-reader、referent fixture群 | D：全てconsumer/protocolを照合済みのstatic data。JSON54、Markdown7、YAML5、TSV1、TXT1の計68。dataであることを理由にconsumerの起動検査を省略しない |

## 7. 外部サービスの対象と応答

| 利用箇所 | 判定と根拠 |
|---|---|
| publication GitHub read | S/D：既存の認可・対象・account・freshness・pagination・original capture。CLIのnonzeroやshape不整合は成功ではない。未試験のshapeを理由に全面parser交換をしない |
| native route metadata | N→C469：実root/flat CLIでもBoolean IDと、後のaccount拒否より先に届いた成功を受理することを再現した。要求ごとの新しい文字列IDと型・値・応答種別で照合し、別要求、先送り成功、不整合なobjectを成功に使わない。元の認証contextと返却metadataは維持する。実account/providerは使っていない |
| native/OpenCode/evaluationの正規認証実行 | S/D：選択runtime、account、credential source、policy、target/effect、sandbox/relay/nonceの既存境界を維持。Nは既述のhost・取得/終了処理。別account/backendへfallbackしない |
| root/template `codex-ci-autofix.yml` の手動明示run | N→C470：workflow eventの入力元を修正し、既存read権限で明示runを取得して要求ID・repo/head repo・対象PR・failed CI/PR-event/completedを照合する。初期の入力源と未照合の選択経路は別に再現し、診断用bridgeを実hosted配送の証明にしない |
| CI自動workflow_run、手動id省略 | N/S/D→C470：同じ狭いrun条件を既存payload/listにも適用し、fallbackの別PR・同branch/SHA受理を防ぐ。D：古い同PRの明示run・自動trigger、fallbackだけのcurrent HEAD・30件の上限、実jobのGitHub/OpenAI認証は維持。30件で候補なしは全履歴の不存在ではない |
| MCP/Linear等の案内とscenario | D/U：文書やscenarioを実adapter・実認可の証明にしない。現行Linearはlocal dry-run/拒否。実装されていない接続を安全な外部callとしない |
| Headroom、SkillSpector、Copier/UV/Orcaの設定依存部分 | U：選択version、必要な接続/認証/loader/configをsource・実installed metadataから確定してから境界を決める。optionalを必須化せず、必要な正規認証も無断で除去しない |

### native応答照合で変更した範囲と残した処理

- `W/native_review_execution.py ↔ T/native_review_execution.py` の一つの `rpc` が、初回取得と実行直前の再取得の両方を処理する。既存counterに要求ごとの新しい128-bit nonceを組み合わせ、完全に一致する文字列IDだけを採用する。接続ごとのnonceを使い回して次のIDを予測できる経路は残さない。
- IDの欠落・別型・不一致、要求と応答の混在を拒否する。正当なIDなしmethod通知は応答にしない。既存のerror・非object result・duplicate key拒否、30秒、1MiB、signalとgroupのcleanupは維持する。汎用protocol controllerや新しい認可条件は追加しない。
- 新しいIDはRPC内部だけに置く。`provider_route` の返却形、元のaccount環境、executable/account identity、完全なaccount metadata digest、実行直前の辞書全体の再比較、claim/start/collectionの束縛は変えない。準備・収集・runner側へIDを配る必要はなく、旧record/receipt schemaも維持する。
- 選択済みinstalled Codex 0.162.1で、[公式のapp-server手順](https://learn.chatgpt.com/docs/app-server)にあるローカルschema生成を実行した。生成された `RequestId` はstring/int64を定義する。これは当該版のwire型の根拠であり、account、provider、model、全版互換の証明ではない。
- 恒久試験は既存の `NativeReviewInputsTest` に追加した。親が明示した既存Bash ELFからown Pythonを `-I -S -B` で起動する使い捨てpeerを使い、実runner CLI、実pipe、既存policyとruntime検査を通す。root/flatで通知・正常応答・別型ID・不整合object・先送り/古い成功・後のnull/errorを確認した。正常系は初回と再取得の両方を通り、account本文が変わるとsynthetic execとstart証拠を作らず停止する。
- fresh-currentと実Copier更新の両方からinstalled CLIへ到達し、先送り成功を拒否した。明示した旧metadata consumerは使い捨てsource内だけに置き、現在版も同じsource inventoryから作る。更新先のmanaged fileへ後からコピーしない。製品、設定、project-owned policy、計画履歴のbytesを保持する。従来のoptional producer欠落baselineは別の試験として残し、fresh成功には読み替えない。
- これらは認証情報を必要としないローカル試験。実native provider/model/指定profileの実行やOSによるreviewerのread-only性は観測していない。正確な製品差分の二つの独立レビュー、own focusedの593件とalignment、正式lint/smoke、コミット後の実installed consumerを通過した。通常の完了保管・managed publish後、親がsource `9b38375` とtask/一時branchの不在を確認した。製品は `2132f4b`。元の採用pinは変えていない。

### CIの対象照合で変更した範囲と残した処理

- 旧root/templateのprepare本文を、選択済み既存Nodeの実CLIで実行した。event入力だけの手動要求はAPI呼出し前に拒否された。`core.getInput` はaction側の `INPUT_*` を読むが、このstepにはPR/run入力のbridgeがない。公開v7 action定義とworkflow入力の説明も確認した。明示した診断用action-input bridgeでは、別PRの明示runと、別PRの同branch/SHAのfallbackを受理した。これは実GitHub workflow上の入力配送や攻撃成立を観測したものではない。
- 手動入力を `context.payload.inputs` から読み、PRの要求・返却番号、repo/head/base、checkoutに使うSHAとrefを確認する。明示runだけは同repoの `getWorkflowRun` で返却IDとの一致を確かめる。CI・PR-event・completed/failure・repo/head repo・関連PRの条件は一つの狭いinline helperへ集め、自動payloadとfallback listにも使う。旧action入力経路や重複したrun条件は残さない。
- 明示runと自動triggerには、新たなcurrent HEAD一致を課さない。修正対象は取得時のPR HEADのまま。ID省略だけは、先頭30件内の対象PR・current HEADの候補を選ぶ。別PR、古いSHA、31件目、欠落・別型・不整合なid、取得失敗を成功にしない。retry、pagination、別account/backend、包括的なcontrollerを追加しない。
- GitHub/OpenAIの既存認証、jobの読取り権限、patch-only、PR checkout前の判定、base由来prompt、dependencyの変更検査、artifact出力は維持する。PRコードから判定helperを読み込まない。CIのplatform管理と実認証を、認証不要のローカル検査へ置換する改修ではない。
- 恒久試験は既存 `GeneratedCiTest` に追加し、実YAMLのprepare本文を実Node childで実行する。client/context/coreはsyntheticで、実サービスへは接続しない。既存 `process_runtime` の環境・有限capture・回収を再利用し、childのPATHにはGit/認証ツールがなく、HOMEや認証情報、NODE_OPTIONSを渡さない。Nodeがない汎用環境を新しい必須依存で停止させず、親の受入れでは実行済みでskipでないことを確認する。
- 実root/template、正常・不整合な応答、古いrun、30件境界、API失敗、新規生成・通常の使い捨てCopier更新を通した五つの試験が通過した。old/currentの差分はCI consumer自身に作り、両sourceへcurrent inventoryを配る。更新先のmanaged codeへ後からコピーせず、製品・設定・policy・履歴のbytesを保持した。追加の実installed smokeで、新規patch_onlyと更新後の旧direct_push回答の両方がpatch-onlyを返し、配布manualが現在版のbytesと一致することも確認した。既存Node24.14.1での観測であり、hosted Node20、実GitHub token/account、provider/modelの実行証明ではない。Plan470の正確な製品差分の独立sourceレビュー、focused598件/alignment、own正式lint/smoke、コミット・完了保管・managed publishは完了記録 `1be54b8` に反映済み。元のsourceレビューを指定native profileやmodelの実起動証明にはしない。

### 検証の前提で見つかった独立した問題

Plan469の未公開authoring時に、親が全Python起動へ追加した `PYTHONSAFEPATH=1` により、未移行の `check-copier-template.py` が隣接packageを読めず停止した。独立診断と同じread-only inventoryモードの比較で原因を確認し、その親側設定だけを戻した。これは全入口の隔離を完了した証拠でも、正式検証を弱める許可でもない。入口の改修は残件のまま。

続く正式lintでは、Plan468のfixtureが「current source overlayには常に差分がある」と仮定し、コミット済みsourceでGit commitに失敗した。436対象とHEADのbytes/mode一致を読み取りで確認し、別の一ファイルTier0 taskで修復した。旧companionを使い捨てsourceに明示し、両方の版にcurrent consumerを配る。最初の候補のdirty-consumer反例とMedium、撤回されたレビューも保持した。修正版の独立レビュー、own taskの正式lint/smoke、古いcloneの反例、コミット後の実consumer試験を通して `3cfa411` をローカル反映した。台帳、元のpin、検証コマンドや保持条件は変えていない。

## 8. 配布・検査への接続と残件の所有

Plan468は既存の `copier_inventory.py`、`check-copier-template.py`、update-fixture source inventory、`test-validation-tools.py`、root `validate-changes.py --early` を使う。新しい包括controller、第二の台帳、汎用Python effect解析器は作らない。新moduleのroot/flat一致、source/generated-required、update overlay、実consumerを区別して登録する。wildcardに既に含まれるパスへ同じ登録を増やさない。
Plan469は同じnative module・既存test domainを使うため、`validate-changes.py` の両module/test対応、root/flat parity、source/generated inventory、update overlay、aggregate importをそのまま再利用する。登録の書換え自体を目的にせず、実際のfresh/update consumerと早期選択の結果を別に確認する。不明な静的対応は引き続き不明とする。
Plan470は既存 `GeneratedCiTest` とaggregate importを再利用する。rootの早期behavioral対応にworkflow二パスを加え、既存source overlayに欠けていた生成側 `CODEX_CI_AUTOFIX.md` を一度だけ登録する。実loopはこのinventoryだけをコピー・stageするので、登録なしではHEADの古いmanualが残り得る。workflow自身の重複登録はしない。生成側selectorの `early_commands` はroot専用suiteを配布しない契約なので、その役割差とuncoveredを維持する。動的Pythonの静的candidateは有効な全membershipの証明にはしない。
実CLIのprint-onlyでは、workflow二パス・既存test domain・root selectorからaggregateが選ばれた。source-overlay inventory自身にも既存distribution診断との対応を付けたが、`covers=False` は維持した。変更したmanual二本、audit、changelog、inventoryのsubstantiveな対応はuncoveredのままで、宣言した正式二コマンドはstill_required。選択だけで実行や網羅を主張せず、個別の実consumer・source review・focused/full検証を受ける。

正確な早期選択と実行結果、fresh-current・disposable updateの挙動、project-owned product/config/policy/history、独立した最終差分レビュー、宣言したfocused/full検証は別々の証拠。既存native installed fixtureの期待された拒否を、新しい版のfresh成功へ読み替えない。更新先へhelperを手でコピーして成功扱いしない。v1.4.5の移行を行う前には `references/orchestration.md` のguardian規則全体を直接読む。

Plan469で既存の全変更向け早期診断を実行すると、alignmentは0、続く `tests/copier-update.sh --require-copier` は1で停止し、後続の選択コマンドは実行されなかった。捕捉したexit128にはnon-repository診断とfilesystem-boundary行があり、validatorの厳密な一行定数とは一致しない。どのshell scenarioかは未追跡で、initial-copy箇所はsourceからの候補にとどまる。Gitの残件として両判定と実callerを調べ、任意のGit失敗を非repoとして通さずに改修する。この停止を再送・免除せず、独立した合法なfixtureと宣言済みfocused/full検証を別に実行する。全体完了前には、必要なGit改修とこの実更新診断の再確認が必要。

Plan471の公開前調査で、変更なしの全scenarioを再送せず、root/flatの実validator CLIだけを合成コピーへ実行した。
通常filesystemの `/var/tmp` では非Gitコピーがexit0になり、別filesystemの `/tmp` では保持ログと同じ二行診断でexit1になった。
exact診断文字列とfilesystem境界の組合せは再現できたが、過去のshell内発生箇所そのものはtraceがなく未確定。
同じ限定診断では、空の `.git` directoryを持つ壊れたコピーが通常filesystemでexit0になることも確認した。
壊れたgitfileとenclosing repositoryは拒否された。
単に二行診断を許容するだけではmarkerの誤受理を残すため、両方を後続のGit改修対象に保持する。
この実診断は、更新scenarioの修復、再確認、正式な失敗解除の証拠ではない。

Plan474は、通常の結果検証とbefore-updateをGit必須に保ち、Git未初期化の初回コピーだけを明示flagへ分ける。
完全な既知の不在応答とcanonicalな祖先を含むmarker不在の両方を確認し、Git確認後の二度目の不在免除を削除する。
`tests/copier-update.sh` の四つのコピー呼出しは同じmode・destinationの関数を使い、正例がpolicy検査へ到達する経路で負例も実行する。
既存parserの恒久試験は与えた合成shellだけを扱い、現在のproducerを読んだり実行したりしない。alignmentもbyte・登録・ownership digest・legacy suffixの指定条件だけの根拠とする。
実装差分v2のnative source reviewは、指定の `change_reviewer` を `fork_turns="none"` で二つ実起動して受けた。親は原本の `gpt-5.6-sol/high/read-only/never`、実際のsource表示と終了を確認し、High/Mediumなしの意見を当該差分だけに受理した。profile名だけの解決、provider内部のweight、OSによる隔離の証明ではない。

修正後に、元の `uv run --locked python3 scripts/validate-changes.py --early --all --json` を当該taskで実行した。alignmentはexit0、実 `tests/copier-update.sh --require-copier` は約199.77秒でexit0、後続を含む八コマンド全てがexit0になった。
この既存fixtureは現在のproducer、新規生成と使い捨て更新、製品・設定・policy・履歴の保持を確認して末尾へ到達した。更新先へhelperを手で補修していない。合成parser成功からの推測でも、同じ全scenarioを二度実行した結果でもない。
返却された `early_diagnostics_only` と正式二コマンドの `still_required`、未対応pathは当時の記録として保持する。その後Plan474は独立した最終差分レビューとown-task正式lint/smokeを通し、製品 `b70fed2`・完了反映 `9fb5601` をローカル反映した。旧失敗原本と過去の正確なshell位置の未確定は維持し、後の成功で原本を上書きしない。

別の限定smokeでは、own-taskの実root/flat CLIを `/var/tmp` とmount-backed `/tmp` の私的fixtureへ実行した。
両側・両filesystemで、通常modeの非Gitはexit1、明示コピーはexit0、空の `.git` markerを追加したコピーはexit1になった。committed ownershipを持つ通常repoは両側ともexit0、コピー指定はexit1だった。
Git確認後にmetadataを取り外す別の実Git fixtureでは、旧sourceがownership検査を省略して返り、修正版はcommitted inventory取得失敗を拒否した。これはCLIとlibraryの限定確認であり、元の全scenario再実行や正式検証の代わりではない。

Plan471の最初の実CLI smokeでは、caller側のGitと不要な非秘密canary、壊れたglobal設定、無関係なGIT_DIRを与えても、質問集合が正しい三labelを返し、root/flat authorityがcommitted sourceのbytesを保持したbundleを作った。
その後、新規生成と通常の使い捨て更新、恒久試験、独立した最終source review、604件のfocusedとalignment、own-task正式lint/smokeを通し、製品 `df8df54`・完了反映 `146d0f4` をローカル反映した。taskと一時branchは撤去済み。
既存source/generated一覧、aggregate、単一update overlayを使い、Plan473でauthorityのroot/flatを配布・整合検査へ接続した。
正式smokeのgenerated `lint-plan-docs.py` には実BrokenPipeを観測した。shell exit0はproducerの修復でもCopier早期診断の解除でもなく、別の残件として保持する。
生成側selectorにはroot専用suiteを配らない既存の役割差を維持する。
後続のpinned closure確認では、このruntime依存も含め、元pinと運用採用の非変更を確認する。

### root専用baseline verifierのGit読取り

Plan475は `R/verify-downstream-baselines.py` のmain checkout特定、candidate origin、baseline origin、ref、committed answersの全五箇所を、既存の `process_runtime.immutable_git_capture` へ移す単位。baseline専用の旧wrapperと二つの直接起動を残さず、repository pathを受ける一つの処理を使う。実Gitの非ゼロは従来のstage別拒否、captureの利用不可・期限・出力超過・decode異常は明示的な `BaselineError` とする。setupではexit2、個々の検証では `baseline_git_unavailable` / environmentとして報告し、後のbaselineを消さない。子のexit statusを捏造しない。

私的な実Gitでは、旧版がcallerのGitを選んで非秘密canaryを渡した。新しい恒久regressionは旧readerで失敗し、修正後の限定domainは20件成功した。別の使い捨てsmokeでも、旧版がreplacementで誤ったanswersを読み、global rewriteで別candidateを受け入れたのに対し、修正版は元のcommitを読み、別candidateを拒否した。linked checkoutと実CLIの二baseline拒否も確認した。早期確認だけでは受け入れず、最終差分の独立レビュー、宣言済みfocused・alignmentとown-task正式二コマンドは完了記録で確認する。

このscriptはroot専用で、生成側の同名利用先はない。既存domainは実root sourceを読み、runtimeも同じrootの既存配置から読めるため、copy listや新moduleの追加は不要だった。実CLIで依存へ到達し、旧版でのregression失敗、計画一覧の整合、実際のcopy対象を重い検証の前に確認した。既存のroot/generated runtimeのbyte・登録整合だけをalignmentへ帰属させ、動作や外部台帳の保持まで証明したことにしない。

長い互換verifierとtriageの起動・環境、ordinary startup、生成側tool、正規writerは変更しない。これらのN/D、他のGit・worktree、child・sandbox・UV/Orca、hook・配布、全producerと既知BrokenPipe、設定依存CLI、pinned closure統合は未完のまま。元実行・未知の消費・採用pinを維持し、このローカル単位の受入れを運用採用にはしない。



残件は親が直列の正規計画で完了させる。次の区分は順序と範囲の保持用であり、未採番の調査を実装開始許可にはしない。

1. metadata/object用Git、worktree保持用Git、正規writer・診断の区別と全直接呼出し。
2. 残るlocal child、sandbox host、UV/Orcaの用途別環境と取得・終了。guardianの正規持続とfailed-start解放。
3. 入口producerから推移するmanaged sourceまでの起動・読込み。既存guardの単一lock identity、dependency、target guard、hook wiring/update配送。
4. 全Python/shell test producer、embedded/direct呼出し、synthetic account evidence、意図した攻撃とtool setup。
5. Plan470で受入れ済みのCI対象照合は再実装せず、設定・version・正規認証が未確認のservice利用先を確定する。既存正規認証と手動の古いrun選択を維持する。
6. 最後にpinned control closureを含む統合。`necessity_control_paths()` にあるcontroller、manifest、parser、restructure、parallel authority、guard、repair、spec-indexと新たな実依存を既存の規則で扱う。元pin変更や運用採用はこのローカル受入れの権限ではない。

raw調査出力と失敗・追加probeは `.agent-artifacts/retired-tasks/` および当該taskの私的artifactに保持する。source censusの一つだけで未調査だったhook/CIは、別のstartup・shell・service調査と親の実producer読取りで補った。最新service追記は元の全報告の代わりにせず、親のboolean/stale応答の実再現も独立した根拠として残す。

この表のN/U、後続計画、未解消指摘が残っている間は全体完了ではない。今回のowner指示はPlan474と次の独立単位Plan475の完了までに実行範囲を限定した。その範囲を終えた後も、残件を削除・完了扱い・棚上げにせず、未完として保持する。
