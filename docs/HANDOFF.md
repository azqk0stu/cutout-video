# Campus Voice 開発引き継ぎ

更新日: 2026-11-26（日本時間）

## 2026-11-26 手動形式を維持して5ステップへ整理

ユーザーが「この形式でもっとすっきり」と依頼。通常版のセルを①準備②素材③解析④編集JSON⑤動画生成の5つに整理。文字起こし/話者推定/候補提案を③へまとめ、解析範囲・人数・候補数・話者/話題機能の設定を冒頭のColabフォームへ集約。HTML編集へ移る場所と、2本目は④⑤のみ再実行することをmarkdownで明示。HTML/JSON手動受け渡し方式は変更していない。

分割ソースをnotebooks/templates/campus_voice_manual.ipynbへ移し、prepare_notebook.pyはそちらを更新してbuild_manual_notebook.pyで通常版を生成する。元の設定代入は結合時に除き、フォームの選択値を後から上書きしない。結合した解析コードはモデルをスタブしたテストで、話者/話題の無効化と候補数設定が保たれ要約入りJSONを出力することを確認。実Colabでの通し操作は未検証。以降の記録より本節とREADMEの5ステップを優先する。

## 現在の採用形式（2026-11-26）

ユーザーが要約・選出理由を追加した時点の形式へ戻すよう明示。28bb66cを基準にweb/、通常版campus_voice.ipynb、prepare_notebook.py、ブラウザテストを復元。JSコピー・Colab内編集・接続方式は通常導線から除外。TEST_SECONDS=0、自動話者推定、時間帯分散候補、字幕抜粋の要約、選出理由は維持。依存指定は競合を再導入しないため、後で確認したST6.3.0/transformers5.23.0/Hub>=1.32,<3を適用（実Colabでの通し推論は未検証）。

最新の使い方はREADME冒頭を参照。Colabで音声アップロード→解析→analysis.json、PCでHTMLとanalysis.jsonと元音声を読み込み編集→clip-edit.json保存→Colabへ編集JSONと任意BGMをアップロードしてMP4生成。作業全体のJSONはHTML再開用、動画生成用ではない。

後続のeasy/liveコード・履歴は削除せず実験版として残す。コピー貼り付け方式の元通常版はnotebooks/experimental/campus_voice_fileless.ipynbに保存し、その版の回帰テストも当該スナップショットへ向ける。prepare_notebook.pyは実験版の自動ビルドを行わない。当時の画面のブラウザ保存再開、単体HTML、合成音声による生成、モデル検証を再実行済み。

以下は過去の試行記録。今後ユーザーが明示しない限り、接続版へ再移行しない。

## 2026-11-20 HTML接続版とColab制約

ユーザーが「音声を送った後はHTMLで全部操作」と希望し、一時接続への変更を承認。その後、公式FAQの無料Colabでノートブックを迂回する外部Web UIへの制限を確認。ユーザーへ、先の外部一時接続案の説明不足を認め、公開サーバーを作らずノートブック内HTMLを標準コールバックで接続する方式へ修正と説明した。外部PC HTML/CloudflareからColabへアクセスするAPIは実装しない。

notebooks/campus_voice_live.ipynbを追加。起動時だけ元音声（任意BGMも）をColab標準アップロードで選び、後は従来web/編集画面にweb/colab_bridge.jsを追加して操作する。解析・試聴・生成はhtml_bridge.pyの単一バックグラウンドジョブ。HTMLがstatusをポーリングし、短い試聴音声・MP4は512KiBごとの標準コールバックで取得。前のジョブが生成中の場合は多重起動拒否、入力時刻/設定/音源名/生成範囲を検証、HTML側はデータ受信までボタンをロック。切断はエラー表示、作業JSON保存を案内。HTTPサーバーやトンネルはない。生成ソースを全埋め込みしGitHubからランタイム取得不要。

検証: Python bridgeの状態・不正入力・動画範囲・チャンク取得、実Chromiumでgoogle.colab.kernel.invokeFunctionをモックした解析→編集→MP4ダウンロード・切断表示。実際のColabのHTML出力・標準コールバック通信・実モデルの通し実行は未確認。次回はlive版の①→セッション再起動→②で表示と動作を確認する。以前の外部HTMLコピー方式等はフォールバックとして維持。

## 2026-11-20 編集は前の静的画面へ戻す

ユーザーが候補確認・編集は前のサイトで行いたいと指定。かんたん版の既定表示をexternal_editor=Trueに変更し、Colabは素材選択/解析、解析入りHTML保存、編集JSONの貼り付け読み込み、動画生成保存に絞った。静的HTMLテンプレートをかんたん版にも埋め込み、HTML保存時に解析結果を安全に挿入。ユーザーは以前の編集画面で試聴・字幕/話者/範囲/動画設定を編集し「Colabへコピー」で戻す。貼り付けはparse_editと字幕時刻照合を行い、既存projectの字幕・選択を更新。新しい貼り付けの読み込みに失敗した場合は旧データで生成しない。Colab内編集コードは互換性とテスト用に残すが、既定UIには出さない。

テストでは解析スタブ→HTML保存→編集データ読み込み→レンダラーへの受け渡し、不正データでの生成防止を確認。実Colabの操作は未検証。現在のアップロードがキャンセル待ちならCancel uploadで閉じてから新版を使う。Cloudflare本番未公開は変更なし。

## 2026-11-20 操作タブ未表示への対応

ユーザー画像で起動メッセージ・表示確認ボタン・VBoxの見出しとログは表示される一方、Tab以下の全操作が欠落。表示確認のクリックは動いており、カーネル通信自体は生きている。ColabのTab表示経路を避けるため、Tabとselected_indexを除き、全コントロールを縦に直接配置。進行状況欄を上部に配置。新たにTabを使用しないこと・主要ボタンが直接存在することをテストし、UIテスト5件成功。Colabでの修正後の表示は未確認。READMEに既存campus_appのTab内部を直接displayする復旧セルを追加し、再インストールせず試せるようにした。

## 2026-11-20 かんたん版の起動問題への修正

ユーザーから①でHub0.36.2とgradio6.31/diffusers0.42等の依存競合、②で何も表示されないとの報告。表示不具合の根本原因は未確定。公開PyPIの最新版メタデータでST6.3.0→transformers>=5,<6、Hub>=1.3,<3、transformers5.23→Hub>=1.31,<3を確認し、かんたん版の指定を更新（Hub>=1.32,<3）。ipywidgetsはColab互換対策として7.8.5に固定。実Colabでの解決・表示・推論は未検証。

colab_setup.pyを追加し、pipとaptの失敗で停止させる。①完了後はセッション再起動必須、②のみ実行と明示。起動関数に段階別のprint、読み込み済みipywidgetsとインストール版の不一致検知、常時表示のHTML案内、表示確認ボタンを追加。再度何も出ない場合は②の起動メッセージの有無と実出力を確認する。

## 2026-11-20 無課金のColab内操作画面

ユーザーが「無課金を優先して操作しやすいColabへ」という方針を選択。新規notebooks/campus_voice_easy.ipynbを推奨入口に追加。従来のcampus_voice.ipynbと静的HTMLは残す。かんたん版は準備と起動の2セルだけ実行し、ipywidgetsの3タブで素材選択・解析・候補確認・前後試聴・範囲/字幕/話者名編集・MP4生成保存・作業JSON保存再開を行う。途中のJSON/HTML受け渡しは不要。有料API・公開トンネル・常設Colab APIは使わない。

scripts/colab_app.pyがUI、pipeline.pyが解析、render_clip.pyが動画生成。build_easy_notebook.pyで関連コードを全て埋め込み、実行時にGitHubからコードを取得する必要をなくした。prepare_notebook.pyからもビルドする。音声アップロードはColabネイティブのfiles.uploadをボタンから使用。素材は固有一時ディレクトリへコピーして同名ファイルによる上書きから守る。試聴は前後5秒を短いWAVへ書き出す。再解析・元音声変更時はチェックを求め、編集破棄を明示。保存MP4は現在の編集内容と一致する場合だけダウンロードできる。

JS3件、Python15件が成功。新UIの検証はipywidgetsを使ったボタンコールバック、解析スタブでの字幕修正・作業保存再開・2本目・再解析保護・エラー後のボタン復帰、および実FFmpegによる合成音声の生成。実際のColabウィジェット表示とブラウザファイル選択、実モデル・実音源の通し実行は未検証。開発環境のipywidgetsは/tmp/campus-widget-depsにインストールして検証し、リポジトリには含めない。

次回はREADMEのかんたん版Colabリンクから①②を実行し、表示されたタブのボタンで確認する。終了前は作業JSONと動画を手元へ保存。ランタイム切断後は元音声と作業JSONを読み込む。

## 2026-11-20 Colabの途中ファイル送信を削減

ユーザーの要望で、最初に元音声と任意BGMをまとめて選択し、以降の編集JSONはコピー＆貼り付けで渡す方式を追加。2本選択時は番号で元音声を指定。編集画面のcopyEditボタンはコンパクトなJSONをコピーし、クリップボード拒否時は選択済みtextareaを表示。Colabのinput欄へ貼り付け、次の動画セルを実行する。INPUT_METHOD=ファイルで旧方式も維持。

候補作成セルが解析データ入りHTMLを生成。準備セルはテンプレートとsave_editor関数の定義のみ、候補作成後にHTMLを出力する。script要素のJSONは「<」をUnicodeエスケープして埋め込み、ブラウザでtextContentをJSON.parse。HTMLを開くと候補は読み込み済み。試聴用の元音声選択はブラウザ制限のため必要。全体構成は静的HTML＋Colab、常設APIなしを維持。

scripts/edit_input.pyで貼り付け／ファイル双方の編集JSONを検証（時刻・字幕・音源名・動画形式・音量）。読み込み失敗時は古いeditを無効化。新方式のブラウザ操作とJSON検証はローカルテスト、実Colabのコピー貼り付け・複数素材選択・ダウンロードは未検証。モデル自体の実音声検証状況は以前の記録参照。

## 2026-11-20 候補の要約・理由表示

候補JSONへsummary、summary_method=extractive-v1、reasons、selection_basisを追加。候補内の代表文を文字bigramの頻度で選び、最大2文・220文字の抜粋にする。追加モデル・APIは不要。候補カードに要約と展開式の選出理由を表示。時間帯確保か得点順の追加かも説明する。旧JSONの理由表示を維持し、要約がない場合は新版での再計算を案内。字幕編集後は解析時点の要約を保持する。JS3件・Python9件成功。実音源の要約品質は未検証。

## 2026-11-20 全編候補と自動話者推定

ユーザー依頼で、TEST_SECONDSの既定値を180から0に変更。候補は解析対象時間を5分割して各時間帯の適格候補を確保し、残りを得点順に補充。前版のsentence-transformersがapt-get行に混入していた不具合を修正。

scripts/speakers.pyを追加。Colabでmicrosoft/wavlm-base-plus-svの声の埋め込みを字幕区間ごと（最大6秒）に算出し、指定人数で凝集クラスタリング。全編PCMはディスクのmemmapで扱い、巨大な波形を一括でRAMに保持しない。初出順に話者1等のラベルを付与。実人数NUM_SPEAKERSはユーザーが指定（既定2）。同時発話や字幕内の話者交代を分離するものではない。推定失敗時は未推定として継続。編集画面で同じ話者名を一括変更できる。単体HTMLとモデルソースをノートブックへ埋め込み済み。

確認: JS3件・Python8件成功。時間帯の分散（50分相当の字幕）、ラベル対応、Chromiumで名前一括変更と保存再開、動画生成等。開発環境にはtorch/transformersがなく、WavLMの実ダウンロード・推論および新版Colabの通し実行は未検証。実音声での推定精度の確認が必要。音源・ユーザーJSON・認証情報は保存しない。

次回: 最新版Colabを開き直して依存インストール→元MP3→TEST_SECONDS=0で全編文字起こし→出演人数を指定して話者推定→候補作成。新しいHTMLでanalysis.jsonと元音声を読み込み、話者名を設定して候補を試聴する。

## 2026-11-16 候補提案・編集画面の改善

ユーザーが編集後の動画生成まで再度報告し、候補提案と編集画面の改善を依頼。scripts/candidates.pyを追加し、30〜60秒の重複を抑えた候補を最大10件提案する。発話密度・発話区間頻度・文字の反応語・終了境界・任意の意味埋め込みによる話題境界で順位付け。話題モデルはColabで実行し、失敗時は他の指標で継続。候補セルを文字起こしセルから分離。prepare_notebook.pyで候補実装も埋め込み、ColabでGitHubからソースを取得する必要をなくした。

編集画面は候補検索、並べ替え、候補ごとの前後試聴、再生位置での範囲指定、選択秒数、未保存状態、冒頭のみ解析したことの表示、PCの2列レイアウトを追加。旧JSONとの互換性を維持。

検証: JS 3件、Python 6件（候補の長さ・重複抑制・話題理由・短い録音、Chromiumで検索・並べ替え・保存再開、合成動画生成）。1280pxと390pxで画面確認。多言語モデルの実ダウンロード・実ラジオでの候補品質、新版Colabでの通し実行は未検証。自動話者分離・音響的な笑い声検出は引き続き未実装。Cloudflareは未公開。

次は新版ノートブックと単体HTMLを使い、実音声で提案候補の品質を確認する。詳細はREADME末尾参照。過去の未実装一覧や再開順は以下に履歴として残すが、最新状態は本節を優先。

## 最新の中断地点（2026-11-13）

ユーザーから「動画できた」と報告あり。ユーザーのColabと単体HTML編集画面を使い、動画生成まで到達した。生成動画自体はこの開発環境で検査していない。解析対象が冒頭180秒か全編か、BGMの有無、画質・字幕品質は未確認。今日はここで終了し、追加の開発・公開は進めない。

### 次回ユーザーが再開する手順

1. PCに保存したcampus-voice-editor.htmlを開く。
2. 「作業全体を保存」で得たcampus-voice-session.jsonと元MP3を読み込む。作業JSONがない場合はanalysis.jsonから再開できるが、字幕修正や選択範囲は保存されていない可能性がある。
3. できた動画の字幕・音量・範囲を確認し、修正または2本目の作成へ進む。全編解析はTEST_SECONDS=0で別途実行する（実施済みかは次回確認）。
4. 動画生成が必要なときだけGitHubのノートブックをColabで開く。ランタイムが切れていたら依存インストールと元MP3のアップロードをやり直す。既存のclip-edit.jsonで動画だけ再生成するなら文字起こしの再実行は不要。元音声アップロード後、編集JSON/BGM読み込みセルと動画生成セルへ進む。

手元に残すもの: 元MP3、campus-voice-editor.html、analysis.json、campus-voice-session.json、clip-edit.json、生成MP4、使ったBGM。これらのユーザーデータをこちらで保存・取得できたわけではない。ブラウザを閉じる前に編集画面で「作業全体を保存」を押すよう案内する。Colabの一時領域は消えるため唯一の保存先にしない。

### 今回のエラーと対処

- Colab Python 3.13.18、faster-whisper 1.2.1、av 19.0.2で `TypeError: open() got an unexpected keyword argument 'metadata_errors'` が発生。依存条件はav>=11で上限なしだった。
- `%pip install -q --force-reinstall "av==16.0.1"` とセッション再起動を案内。ユーザーは再起動後、最終的に動画生成成功を報告。再起動後のavバージョンの再取得はしていない。
- 再発防止としてリポジトリのインストールセルにもav==16.0.1を指定した。新しい組み合わせをこの開発環境で文字起こし実行したわけではない。
- 編集JSONセルの `KeyError: 'start'` は、start/endを持たないJSONを選んだことによる。analysis.jsonや作業全体のJSONではなく、編集画面の「Colab用の編集JSONを保存」で得たclip-edit.jsonを選ぶ。
- 元音声は解析JSONのaudio_nameと同名が必要。画面には `JJ_Campus_Voice_2026-10-04 (1).mp3` と表示されていた。PCで見つからない場合はColabで `files.download(str(audio_path))` により取得できる。自動で付いた番号には注意する。

## 今回の回収と保存

新環境 /workspace には旧ソースが存在しなかった。GitHub azqk0stu/cutout-video は git ls-remote と clone でブランチのない空リポジトリと確認した。
旧環境の起動を再試行せず、旧チャット「cutout-videoをセットアップ」（01a1677b-a08c-704e-b1dd-908a4951c098）の実装履歴からファイル作成・修正コマンドを回収し、時系列に適用した。旧ディスクの直接コピーではないため、履歴に記録されていない変更の有無は確認できない。

回収対象: web/ の5ファイル、notebooks/campus_voice.ipynb、scripts/ の2ファイル、tests/ の3ファイル、package.json、.gitignore、README.md、docs/CLOUDFLARE.md。本書を追加し、GitHubへ通常のpushで保存する。force pushは使用しない。保存コミットはGit履歴で確認すること。旧環境は削除していない。

## 目的と設計

個人用の学内ラジオ切り抜きアプリ。月1本・約50分の音声から30〜60秒の動画を2本ほど作る。目標は文字起こし、意味による話題分け、話者分離後の名前入力、笑いや会話の活発さから5〜10候補を提示し、人が前後を試聴して字幕・範囲を修正し最終決定すること。

無課金を優先し、メモリの少ないPCに重い処理をさせない。
- Cloudflare Pages: 静的な編集画面（web/、ビルド不要）
- Google Colab: 文字起こし・解析・動画生成
- JSONを手動で受け渡す。Colabを常設APIにしない。

## 回収した実装

- faster-whisper smallによる日本語文字起こし、無音境界と発話密度による候補抽出。
- 元音声のローカル試聴、前後10秒試聴、範囲・字幕・話者欄・タイトル編集。
- 作業全体のJSON保存・再読み込み（kind=campus-voice-session、projectとselectionを保持）、Colab用clip-edit.json出力、未保存警告、読み込みデータ消去。
- FFmpegによる単色背景、ASS字幕、任意BGM（音量・フェード）付きMP4。9:16、1:1、16:9。
- Colab初回はTEST_SECONDS=180。0に変えると全編。途中字幕checkpointあり。
- Colabから単体HTML編集画面を取得でき、Cloudflare公開前でも利用可能。

未実装: 意味による話題分析、自動話者分離、笑い声検出、背景画像選択、動画へのタイトル表示。現在の話者欄は手入力のみ。候補は意味や笑いを理解して選んでいるわけではない。

## 今回の検証

回収後の新環境で成功:
- npm test: JSモデルテスト3件。
- python -m unittest discover -s tests -p '*_test.py': Pythonテスト4件。ノートブック構文、単体HTMLの依存埋め込み、実Chromiumで字幕・話者修正→作業保存→再読み込み→編集JSON出力、合成音声でBGMあり／なしのMP4生成。
- ローカルHTTP配信、app.js/model.js/style.cssの応答、JS構文確認。

回収時点では実ラジオ音声・実Colab・Cloudflare本番は未検証だった。その後ユーザーがColabで動画生成成功を報告した（上記参照）。Cloudflare本番配信は引き続き未検証。

## 開発と再開手順

```sh
cd /workspace/cutout-video
npm test
python -m unittest discover -s tests -p '*_test.py'
npm run dev
```

Node.jsとPython 3を利用。PythonテストにはFFmpeg/ffprobe、Python Playwright、/usr/bin/chromiumが必要。今回の環境には存在し、追加インストールなしで実行できた。

webを変更したら `python scripts/prepare_notebook.py` でノートブックの単体HTMLにも反映する。配布ZIPは `python scripts/package_cloudflare.py`。ZIPはリポジトリの親に生成され、Git保存対象外。

次は実音声でColabの冒頭180秒を試し、字幕・候補・動画を確認する。その後TEST_SECONDS=0で全編を解析し、Cloudflare公開と未実装機能の追加を進める。

## Cloudflare

未認証・未公開。旧環境ではログイン開始時にdash.cloudflare.comへの通信が403で失敗。旧設定の許可候補はdash.cloudflare.com、api.cloudflare.com、*.pages.devだった。今回の環境はnetwork policyがunrestricted/enforcedと観測されたが、Cloudflare認証・接続自体は再検証していない。旧設定や認証が引き継がれたと仮定しない。

ログイン候補は `wrangler login --device --browser=false`。ユーザーのブラウザ承認が必要。秘密情報をチャットへ貼るよう要求しない。公開はユーザー許可済み。詳しいPages設定はCLOUDFLARE.mdを参照。

## データ

実音源はJJ_Campus_Voice_2026-10-04.mp3。旧添付は32MiB超で開発環境へ取得できなかった。ユーザー側Colabではその後動画生成まで到達した。ユーザーがColabで元MP3を選択する必要がある。

音声・動画・解析結果・字幕データ・認証情報をGitHubへ含めない。ColabはDriveへ自動保存しない。編集画面のファイルはブラウザ内で処理する。保存JSONと元音声は別管理。Colab上のデータはランタイム削除、手元のファイルは個別削除する。
