# AIBSA_AISupportManual

ProtoModel

## 菓結（仮称） 開発ガイド

老舗和菓子店の販売研修を想定した、1人用のローカル試作です。日報から共通手順を探し、選択した手順と日報を保存します。手順の改訂後は、関連するメモの新旧の内容を比較できます。架空データだけで試してください。

[80％・100％技術目標](docs/GOALS.md) ｜ [12月の検収条件とGit共有方法](docs/CHECKPOINT.md) ｜ [事業検討の引き継ぎ](docs/DOTS.md)

## GitHubから取得する

SHA-256形式のリポジトリです。対応するGitで新しいフォルダーに複製してください。以前のSHA-1形式の配布版を使っている場合は元の作業を残して、新しい複製に必要な変更だけを移してください。

```powershell
git clone https://github.com/dollkiller/AIBSA_AISupportManual.git
cd AIBSA_AISupportManual
.\setup.cmd
.\start.cmd
```

初回はPython 3.12（64ビット）とインターネット接続が必要です。

## このPCで開始

1. このフォルダーの **start.cmd** をダブルクリックします。自動でブラウザが開きます。通常は http://127.0.0.1:8765/ です。使用中のときは別の空きポートを使います。
2. 「包装代」を押す → 「関連する手順を探す」→ R01を保存します。「のしの名入れ」でも別の手順を保存します。
3. 「共通手順」→ R01「改訂する」→ 例として22円を25円に変更 →「承認して反映」。個人メモでR01だけに要再確認が付きます。旧版と比較して「変更を確認しました」を押します。金額は架空です。
4. PC版では「共通手順」→「手順書のPDFを登録」から samples/manual.pdf を選び、「資料を登録する」を押します。samples/update.pdf では変更と新規手順を個別に承認し、出典を確認できます。手順を後で選びたいときは「日報だけ保存」を使用します。
5. 終了は起動した黒い画面で Ctrl+C。PC版データは data/kayui.sqlite3 に残ります。まっさらな状態に戻したい場合は、停止してから data フォルダーを別名に変更して再起動します。

## 新しいWindows PC

Python 3.12（64ビット、PATH登録またはpyランチャー付き）を使います。ソースZIPは展開してから、初回だけ setup.cmd を実行します。インターネット接続が必要です。仮想環境の有効化とPowerShell設定の変更は不要です。PC版の利用にNode.jsやAndroid SDKは不要です。

```powershell
.\setup.cmd
.\start.cmd
.\verify.cmd
```

開発中はVS Codeで kayui フォルダーを開き、.venv のインタープリターを選択してください。Python拡張とPython DebuggerがあればF5でも起動できます。変更の自動反映を使う場合は、start.cmd を止めて次を実行します。

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload --reload-dir app
```

ブラウザで /api/health を開くと状態を、/openapi.json でAPIの仕様を確認できます。テストは一時DBを使います。実行時のHTTPクライアントの非推奨警告は現行のテスト用ライブラリの組み合わせによるものです。

## Android・iOS で動かす

スマホ版はCapacitor 8.7.1でHTML・CSS・JavaScriptを端末に格納します。通常はサーバー不要のデモで、日報、手順検索、手順改訂、メモ、再確認が動きます。PDF読取はPython版に含まれます。PCとスマホのデータは別々です。端末の保存領域を消すとメモも失われます。

- 既存のAndroid用APKは検証用のデバッグ署名です。ストア公開用ではありません。アプリIDは仮の jp.kayui.training です。
- Windowsでの再ビルドはNode.js 24、JDK 25、Android SDK 36、Gradle 9.1.0で確認しました。SDK位置は ANDROID_HOME または %LOCALAPPDATA%\Android\Sdk です。android-debug.cmd を実行すると依存関係の準備、画面の同期、APKビルドを行います。出力は android/app/build/outputs/apk/debug/app-debug.apk です。端末へのインストールや公開は自動化していません。
- iOS用はMacでソース一式を展開し、Node.js 24とXcode 26以上を用意します。下記を実行し、XcodeでAppとiPhoneシミュレーターを選んで実行します。実機用には開発チームと署名、固有のBundle IDを設定してください。対象はiOS 15以降。WindowsではXcodeプロジェクトの生成・画面同期まで確認しました。[Capacitor 8のiOS公式手順](https://capacitorjs.com/docs/v8/ios)

```sh
npm ci --ignore-scripts
npm run ios
```

Android Studioから開く場合は npm ci --ignore-scripts 実行後に npm run android を使います。画面を変更したら npm run mobile で両プロジェクトに反映します。dist とネイティブプロジェクト内の public は生成物です。編集先は app/static です。Node.js単体で node --test tests/mobile.test.cjs を実行できます。

### 将来のAPI接続

KAYUI_MOBILE_API を設定せずにビルドすると端末内モードになります。開発者向けに、モバイル画面から別途用意した認証済みHTTPS APIを呼ぶ構成も選択可能です。環境変数 KAYUI_MOBILE_API に末尾のスラッシュを含まないHTTPSオリジンを渡し、再ビルドすると /api 以下を参照します。端末内データの移行・同期は行いません。秘密鍵やトークンは変数に含めないでください。

この配布版は単一ユーザーのデモです。複数人で利用する前に、利用者認証、店舗・所有者ごとのアクセス制御、承認権限、操作履歴、保存期限と削除、HTTPS、許可ホストの設計および検証が必要です。APIは起動時にループバック接続に限定しています。現状のまま外部に公開しないでください。

## 作業分担の提案

| 担当 | 主な編集先 | 次の開発内容 |
|---|---|---|
| A 要件と評価 | tests、samples | 未使用の評価問題を別に作成、性能記録 |
| B 共通手順 | app/store.py、app/main.py | 承認権限の分離、履歴表示、改訂版出力 |
| C AI | app/search.py | 意味検索と現行の上位3件検索を同じ問題で比較 |
| D 新人の画面 | app/static/ui.js、style.css | 苦手項目の振り返り、翌日の復習 |
| E 統合 | run.py、mobile.mjs、android、ios | 認証・権限、端末テスト、連携方式の設計 |

### 現在の判定範囲

- 検索は文字1〜3グラムのTF-IDFとコサイン類似度です。個人の日報は検索語として扱い、モデルの学習や外部AIへの送信は行いません。スマホ版に同じ計算の実装があります。両版とも同梱の模擬日報30件で上位3件に正解が入ったものは23件です。未知データでの性能や教育効果を示す値ではありません。
- 改訂の影響判定は手順IDと版の比較です。注文条件や文章の意味による影響判定、AIによる自動承認、復習問題生成、ログインは未実装です。本人が選ぶ方式を採用しています。
- samples/manual.pdf はテキストPDFの検証用です。2 MB以下・5ページ以内、1行にRと数字2桁のID、空白、手順本文の順です。画像OCRや汎用帳票の自動解析は対象外です。架空の信頼できるファイルだけを使ってください。
- Gitの共有対象はソース、ロックファイル、架空のサンプル、テストです。.venv、node_modules、端末の署名情報、実データは共有しません。
