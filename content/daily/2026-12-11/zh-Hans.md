---
title: "客户支持记忆：保留并召回带时间戳的事实"
description: "在 TypeScript 中使用 AINS Brain SDK 存储终端用户的发言及其时间戳，并召回用于解答的事实。"
slug: "customer-support-store-and-recall-facts"
lang: "zh-Hans"
date: "2026-12-11"
topic: "support-agent-store-recall"
source: "en"
index: false
publish: false
checks: {"pass":false,"results":{"front_matter":"pass","banned":"pass","language_claims":"pass","facts":"pass","code":"pass","links":"pass","length":"pass","structure":"pass","back_translation":"fail","gate":"fail"},"reasons":["back_translation: meaning did not match the source (score 0.95)","gate: language gate: zh-Hans is pending (it needs a passed production check)"]}
back_translation: {"checked":true,"required":true,"pass":false,"score":0.95,"on":"2026-12-11","differences":["Comments inside the TypeScript code sample in BACK are translated into Chinese instead of remaining in English."]}
published: {}
---

## 一个送货地址问题

一位客户在二月份联系您的支持聊天室，给出了一个简单的指示：“请将我的订单寄送到利兹榆树街12号（12 Elm Street, Leeds）。”支持系统记录了该消息。几个月来一切顺利，包裹都按要求送达。同年晚些时候的九月份，客户再次来到支持聊天室更新信息：“我搬家了。从现在起请将我的订单寄送到布里斯托尔港口路4号（4 Harbour Road, Bristol）。”在此次更新后不久，便产生了一笔订单。

然而系统却将包裹寄到了利兹榆树街12号。

客户再次联系支持团队，因在给出明确指示后包裹仍被寄往旧地址而感到沮丧。这种情况代表了自动化客户服务中一种常见的故障。

## 为什么代理会出错

客户搬家了。您的支持代理仍将物品寄往旧地址。当对话记录在数月或数年中不断累积时，自动化系统会在其记录中遇到多条相互矛盾的陈述。这两个地址都存在于过去的聊天日志中。

如果不追踪每条陈述发生的时间以及新陈述如何修改较早的陈述，代理会将两句话都视为有效事实。它可能会仅仅因为较早的记录更早被记入而先找到它，或者以相同的权重对待这两条陈述。它无法自行区分哪条陈述反映了客户的当前状态。它未能识别出九月份的陈述替代了二月份的陈述。

## API 设计理念

AINS Brain 是专为 AI 代理打造的记忆 API。该服务处于公开测试阶段（东京区域，asia-northeast1）。它存储关于应用程序每个终端用户的带时间戳事实。

两项核心操作解决了这种情况：retain 与 recall。两项功能均处于预览状态。

retain 操作（`POST /v1/memories`）将单个终端用户的文本存储为事实，每条事实都附带其来源句子及发言时间。关于同一事项的较新事实会替代较旧事实，而较旧事实会保留在历史记录中。它不存储文件、图像或音频。它不会自行判定某个已存储的事实从未属实。

recall 操作（`POST /v1/recall`）返回回答通俗提问的事实，最接近的匹配项排在最前，每条事实都附带其源句子、发言时间以及关于其来源的一句话说明。它不会代您编写回答；它返回事实。除非获得某位终端用户的授权，否则它不会跨终端用户进行检索。

通过对事实附带时间戳并将其与原始源句子关联，API 保持了当前真实状态的准确全貌，同时在历史记录中保留了早期事实。

## TypeScript 代码示例

`ains-brain` npm 包可直接连接至该服务。以下是初始化客户端、保留用户两条陈述并召回应解答订单寄送地的事实的方法：

```ts
import { AinsBrain } from "ains-brain";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

// 存储二月份的初始送货地址
await brain.retain({
  user_id: "user-123",
  text: "Please ship my orders to 12 Elm Street, Leeds.",
  occurred_at: "2026-02-03T10:00:00Z"
});

// 存储九月份更新后的送货地址
await brain.retain({
  user_id: "user-123",
  text: "I moved. Ship my orders to 4 Harbour Road, Bristol from now on.",
  occurred_at: "2026-09-14T10:00:00Z"
});

// 召回答复订单应寄往何处的有效事实
const response = await brain.recall({
  user_id: "user-123",
  query: "Where should my orders ship?"
});

for (const item of response.facts) {
  // 打印召回的事实文本及其源自的句子
  console.log(item.fact);
  console.log(item.source_text);
}
```

## 如何在代理中使用它

将此集成到代理工作流中涉及两个步骤：在聊天交互期间存储传入消息，以及在执行任务之前召回事实。

当发生支持聊天交互时，将终端用户文本连同时间戳 `occurred_at` 直接传递给 `brain.retain`。在我们的示例中，第一次调用存储了该事实：“用户希望将订单寄送到利兹榆树街12号。”当客户在九月份发送变更时，您再次调用 `brain.retain`，附带 `text: "I moved. Ship my orders to 4 Harbour Road, Bristol from now on."` 和 `occurred_at: "2026-09-14T10:00:00Z"`。retain 方法会存储新事实：“用户已搬家，并要求从现在起将订单寄送到布里斯托尔港口路4号。”在其返回的 `superseded` 数组下，列出了较旧的事实，确认二月份的地址已被替换。

当某项操作需要客户详细信息时（例如派送订单或答复客户咨询），调用 `brain.recall` 并附带类似于“我的订单应该寄到哪里？”的问题。API 将检查该用户已存储的事实。`brain.recall` 不会返回过时数据，而是给出指向布里斯托尔港口路4号的有效事实。`response.facts` 中返回的每个条目都提供结构化属性，包括 `fact`、`source_text`、`said_at`、`effective_from` 和 `why`。`why` 属性提供了一句话来解释该事实的来源，使代理能够审查选择给定地址的原因。

如果您的应用程序需要获知过去某个特定时间点有效的内容，`brain.recall` 还接受 `as_of` 时间戳。例如，调用带有 `as_of: "2026-05-01T00:00:00Z"` 的 `brain.recall` 会调出较早的事实：“用户希望将订单寄送到利兹榆树街12号。”这种能力确保了您的支持记录随时间推移仍完全可追溯，而不会在当前的运营中带来发货错误的风险。

## 立即体验

AINS Brain 已上线公开测试（东京区域，asia-northeast1）。无需信用卡即可获取免费测试密钥；正式密钥采用预付费额度。了解详情并开始使用：https://dev-brain.ai-no-te.io/?ref=blog-support-agent-store-recall
