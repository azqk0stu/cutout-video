# Defender検出報告と配布保留

状態: 調査中。安全性および誤検知を確認していません。

2026-12-25、Windowsでv0.2.1配布ZIPのダウンロードがブロックされたとの報告を受領しました。提示された保護履歴はHTMLを対象とし、検出名はMicrosoftの詳細ページで確認された `Trojan:Script/Ulthar.A!ml` です。「検疫に失敗しました」と表示されています。これだけでは端末で何が実行されたか、感染が成立したか、誤検知かは判断できません。

## 対象ファイル

- 配布版: v0.2.1、ソースコミット `ac77570a98476fe774b2dbbabe218fc7355d5b34`
- ZIP: `campus-voice-app.zip`
- ZIP SHA256: `5ebf73aada064a0210ff58fc981557929ad9dd790701b1283ab25eeea9afc292`
- 検出対象: `campus-voice/campus-voice-editor.html`
- HTML SHA256: `b1a2bc7fb3d6b6f8389c0276ec5372c85210d45980e530f51e8d2e445cc8572c`

個人のファイルパスやスクリーンショットはリポジトリへ保存していません。

## 実施した静的確認と限界

公開ZIPのCRCと同梱SHA256一覧が一致しました。ZIPのノートブックは上記コミットと一致し、HTML内のJavaScriptはweb/model.jsとweb/app.jsから生成される内容に一致しました。埋め込みのフォント1件・音声6件もリポジトリ内の対応する元資産と一致しました。

確認したHTMLのスクリプトにeval/new Function/ActiveX/WScript/child_process、fetch/XMLHttpRequest/WebSocket/sendBeacon、innerHTML/document.writeは見つかりませんでした。これは限定した静的確認であり、マルウェアの不在やDefenderの誤検知を立証するものではありません。

この実行環境ではMicrosoft Defenderを実行できず、検出の再現・陰性確認は行っていません。機能テストの成功もアンチウイルス検査の代わりにはなりません。埋め込みデータ量などが検出原因だとは断定していません。

## 配布上の対応

- mainの配布ZIPを取り下げ、READMEと既存リリースに配布保留を案内します。
- 過去のGitコミット・タグには対象物が残ります。調査用の履歴であり、旧版やSource code ZIPの利用を勧めるものではありません。
- 検出を避ける目的のファイル名変更、再圧縮、エンコード変更、保護の無効化・除外登録は案内しません。
- 作業JSONや元音声はこの報告だけで危険とは判定できません。調査のために公開へアップロードする必要はありません。

## 再開に必要な確認

Microsoftへのファイル分析依頼、最新のDefender定義による隔離環境での再検査、検出原因の調査が必要です。分析依頼は未提出です。確認前に「修正版」「安全」と称する置換ZIPを公開しません。

Microsoftの公式分析窓口: https://www.microsoft.com/en-us/wdsi/filesubmission
