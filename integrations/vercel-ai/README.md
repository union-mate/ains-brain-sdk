# Vercel AI SDK + AINS Brain

Give any Vercel AI SDK (`ai`) agent dated long-term memory with verbatim sources and point-in-time `as_of` recall.

## Install

```bash
npm install ains-brain ai zod
```

## Usage

Copy [`memory-tools.ts`](./memory-tools.ts) into your project:

```typescript
import { AinsBrain } from "ains-brain";
import { generateText } from "ai";
import { createAinsBrainTools } from "./memory-tools";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

const { text } = await generateText({
  model: yourModel,
  tools: createAinsBrainTools(brain, "opaque-user-id"),
  maxSteps: 4,
  prompt: "Remember I switched my shipping address to 88 George St, Sydney.",
});
```
