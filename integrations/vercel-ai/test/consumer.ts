// Compiled only (npm run typecheck): the tools fit generateText's and streamText's tool sets as a user writes them.
import { AinsBrain } from "ains-brain";
import { generateText, streamText, type LanguageModel } from "ai";
import { createAinsBrainTools, type AinsBrainTools } from "ains-brain-ai-sdk";

declare const model: LanguageModel;
const brain = new AinsBrain({ apiKey: "ainsb_test_x" });
const tools: AinsBrainTools = createAinsBrainTools(brain, "user-123", { asUserId: "user-456" });

export async function use() {
  const r = await generateText({ model, tools, prompt: "Where do I live?" });
  streamText({ model, tools: { ...tools }, prompt: "Where do I live?" });
  return r.text;
}
