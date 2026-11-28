# クラウドの定期タスクの設定（毎日 18:07 と 21:37）

Claude Code のクラウドの定期タスク（scheduled tasks。前の名前は routines）で、子どもの数学のまちがいを見て、アドバイスを書きもどします。PC の電源が切れていても動きます。サブスクの使用量を使います（追加の料金はかかりません）。

先に済ませておくこと：
- `gas/README.md` の設定（Apps Script の URL と合言葉）
- `DEPLOY.md` の GitHub のリポジトリ作り（このタスクは、そのリポジトリを読みこんで動きます）

画面の表示名は、Claude の更新で少し変わることがあります（お試し版の機能です）。

## 1. 新しい定期タスクを開く
1. ブラウザで [claude.ai/code/routines](https://claude.ai/code/routines) を開く（Claude のデスクトップアプリなら「Code」タブの左の「Scheduled」→「New task」→「Cloud」）
2. 「New task」（または「New routine」）を押す。「Create with Claude」と「Set up manually」が出たら「Set up manually」

## 2. 名前と指示
- 名前：`勉強アプリの分析`
- 指示（プロンプト）に、次をそのまま貼る
  ```
  リポジトリの parent-task/analyze_prompt.md を読んで、そのとおりに実行してください。リポジトリのファイルは変えず、コミットもプッシュもしないでください。
  ```

## 3. いつ動かすか
1. 「Trigger」で「Schedule」を選び、「Daily（毎日）」、時刻は **18:07**（日本時間で入れる）
2. 「＋」を押して、もう1つ「Schedule」を足し、「Daily」、**21:37**

## 4. リポジトリ
「Repository」で、子ども用アプリのリポジトリ（例：`benkyo-kid`）を選ぶ

## 5. 環境（通信先と合言葉）
1. 「Cloud environment」の雲のボタンを押し、新しい環境を作る（名前：`benkyo`）
2. 「Network access」を「Limited」にして、「Allowed domains」に次の2つを入れる
   ```
   script.google.com
   script.googleusercontent.com
   ```
   「Allow package managers」はチェックしたまま
3. 「Environment variables」に次の2つを入れる
   ```
   BENKYO_GAS_URL=（Apps Script のウェブアプリの URL）
   BENKYO_APP_TOKEN=（合言葉）
   ```
   この環境は自分のアカウントだけのものにして、ほかの人と共有しない
4. 保存して、この環境を選ぶ

## 6. モデルとコネクター
- モデル：Sonnet でよい（使用量が少なめ）
- 「Advanced settings」→「Connectors」：全部外す（このタスクには要らない）

## 7. 作って、試す
1. 「Create」を押す
2. 詳しい画面の「Run now」を押して、1回試す
3. 「History」のいちばん上の実行を開いて、最後に「見た画像の枚数、書きもどした件数」が出ているか確かめる
4. スプレッドシートの `daily_feedback` に今日の行ができていれば成功。子どものアプリで「記録」タブの「アドバイスを読む」を押すと出ます

## うまくいかないとき
- 「Apps Script につながりませんでした」：5 の「Allowed domains」を確かめる
- 「設定されていません」：5 の「Environment variables」を確かめる
- 「ことわりました：unauthorized」：合言葉が Apps Script の `APP_TOKEN` と同じか確かめる
- 止めたいとき：詳しい画面の上のスイッチを切る（設定は残ります）
