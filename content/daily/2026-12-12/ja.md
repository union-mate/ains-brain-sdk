---
title: "AINS Brainのテストキーで生徒の過去の進捗を想起する"
description: "テストキーが定型デモ人物のサンドボックスにアクセスする仕組みと、本番キーを使用する前に過去の日付時点の日時付き事実を想起する方法について解説します。"
slug: "recalling-student-progress-test-keys-as-of"
lang: "ja"
date: "2026-12-12"
topic: "ai-tutor-test-key"
source: "en"
index: false
publish: false
checks: {"pass":false,"results":{"front_matter":"pass","banned":"pass","language_claims":"pass","facts":"pass","code":"pass","links":"pass","length":"pass","structure":"pass","back_translation":"fail","gate":"pass"},"reasons":["back_translation: meaning did not match the source (score 0.95)"]}
back_translation: {"checked":true,"required":true,"pass":false,"score":0.95,"on":"2026-12-12","differences":["Comments in the TypeScript code sample were translated to Japanese instead of remaining in English."]}
published: {}
---

## トピック移行における課題

数学のシラバスに沿って生徒の進捗を追跡する自動チューターを想定してみましょう。年度の初め、2026-02-10T16:00:00Zに生徒は次のように記録します：「現在の数学のトピックは分数です。」数か月が経過し、2026-10-20T16:00:00Zに生徒は次のように記録します：「現在の数学のトピックは小数になりました。」その後、チューターは2026-04-01T00:00:00Zに予定されていた復習課題を評価する必要があります。

時間の明確な把握がない場合、よくある失敗が発生します。生徒は小数に進んでいるにもかかわらずチューターが分数の演習を出題し続けたり、逆に春学期の間であっても生徒が常に小数に取り組んでいたとチューターが見なしたりします。4月のコースワークの文脈で「どの数学のトピックに取り組んでいますか？」と尋ねられた際、現在のトピックで答えてしまうと指導計画の一貫性が損なわれます。

## なぜエージェントは間違えるのか

典型的なエージェントの構成は、静的なストレージや以前の記録を上書きする単純な更新に依存しています。エージェントが新しい状態を記録すると、以前の詳細は消失します。過去の期間について尋ねられた際、エージェントは時間的な認識を欠いているため、ストアの先頭にあるものを返してしまいます。

履歴エントリが生のトランスクリプトとして保存されている場合でも、トランスクリプトに対する検索は、選択された時点で有効だった状態ではなく、より新しい発言を取得しがちです。エージェントは、2026-04-01T00:00:00Z時点で真実だったことと、2026-10-20T16:00:00Z時点で真実となったことを切り分けることができません。

## APIのコンセプト

AINS BrainはAIエージェント向けのメモリAPIです。アプリの各エンドユーザーに関する日付付きの事実を保存します。このサービスはパブリックベータで稼働しています（東京リージョン、asia-northeast1）。

料金を支払う前に検証を行えるよう、カード不要の無料テストキーが利用可能です。本番キーは前払いのクレジットを使用します。テストキーが実際のデータに触れることはなく、請求も発生しません。定型のデモ人物を読み取り、キー固有の小さなスクラッチエリアに書き込みます。すべての回答にはAINS-Environmentヘッダーでliveまたはsandboxが示されます。サンドボックスは代替環境であり、小規模でキーごとに独立しており、実際のメモリと同等の品質ではありません。

このサービスはプレビュー版の`as_of`機能を提供しています。`recall`時に`as_of`を設定すると、現時点で把握されている、その日時に真実だった事実で回答します。テストキーでは`occurred_at`が適用されないため、`as_of`はデモ人物の日付のみに基づいて回答します。これにより、開発者は本番ユーザーに向ける前に、エージェントがタイムラインの問い合わせをどのように処理するかを確認できます。

## TypeScriptコード例

npmの`ains-brain`パッケージがクライアントを提供します。次のコードは、`as_of`を指定して`recall`を使用する方法を示しています：

```ts
import { AinsBrain } from "ains-brain";

// クライアントを初期化
const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

async function run() {
  // 過去の日付時点で真実だった事実を想起
  const recallResponse = await brain.recall({
    user_id: "tutor",
    query: "Which maths topic am I on?",
    as_of: "2026-04-01T00:00:00Z",
  });

  for (const recalledFact of recallResponse.facts) {
    // 想起された各事実を出力
    console.log(recalledFact.fact);
  }
}

run();
```

## エージェントでの活用方法

これをエージェントのワークフローに組み込むには、4つの簡単なステップが必要です：

1. 2026-04-01T00:00:00Z時点の進捗評価など、特定の日付に関わるユーザーからの質問や復習タスクを受け取ります。
2. `user_id`、`query`、および対象日時を`as_of`に渡して`brain.recall`を呼び出します。
3. `RecallResponse`から返された`facts`配列を読み取ります。各`RecalledFact`エントリには、指定日時に真実だったことを表す`fact`、`valid_from`、`valid_to`などのフィールドが含まれています。
4. 取得した事実をエージェントのロジックに渡し、適切な学習教材を選択します。

開発中は、テストキーを使用することで費用を発生させず、実際の生徒の履歴を変更することなく、呼び出しをデモ人物にルーティングできます。想起の動作が確認できたら、テストキーを本番キーに置き換えることで、まったく同じロジックを実際の生徒アカウントに適用できます。

## 試してみる

無料のテストキーはカード不要で利用できます。https://dev-brain.ai-no-te.io/?ref=blog-ai-tutor-test-key のサンドボックスでメモリの問い合わせのテストを開始してください。
