// Compiled only (npm run typecheck): the tools fit a Mastra Agent's tools, fixed or per request, as a user writes them.
import { AinsBrain } from "ains-brain";
import { Agent } from "@mastra/core/agent";
import type { MastraModelConfig } from "@mastra/core/llm";
import { MASTRA_RESOURCE_ID_KEY } from "@mastra/core/request-context";
import { createAinsBrainTools, type AinsBrainTools } from "ains-brain-mastra";

declare const model: MastraModelConfig;
const brain = new AinsBrain({ apiKey: "ainsb_test_x" });
const fixed: AinsBrainTools = createAinsBrainTools(brain, "user-123", { asUserId: "user-456" });

export const one = new Agent({ id: "one", name: "One", instructions: "Use memory.", model, tools: fixed });
export const perRequest = new Agent({
  id: "per-request",
  name: "Per request",
  instructions: "Use memory.",
  model,
  tools: ({ requestContext }) => createAinsBrainTools(brain, requestContext.get(MASTRA_RESOURCE_ID_KEY) as string),
});
