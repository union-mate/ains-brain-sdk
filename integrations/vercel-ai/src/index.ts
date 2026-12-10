// AINS Brain memory tools for the Vercel AI SDK (`ai` 5, 6 and 7): `generateText`, `streamText` and agents.
// Each tool acts for one end user, fixed when the tools are made: the model never chooses whose memory it reads.
import type { AinsBrain, Correction, History, Pending, RecallResult, RequestOptions, RetainResult } from "ains-brain";
import { tool, type Tool } from "ai";
import { z } from "zod";

export interface AinsBrainToolsOptions {
  /** Another of your end users acting on userId's memory under a grant (sent as the AINS-As-User header). */
  asUserId?: string;
}

/** The four tools, typed by input and output only, so the declarations depend on nothing but `ai` and `ains-brain`. */
export type AinsBrainTools = {
  remember_fact: Tool<{ text: string; occurred_at?: string }, RetainResult | Pending>;
  recall_facts: Tool<{ query: string; limit?: number; as_of?: string }, RecallResult>;
  correct_fact: Tool<{ fact_id: string; kind: "update" | "never_true"; note?: string }, Correction | Pending>;
  fact_history: Tool<{ fact_id: string }, History>;
};

const time = (what: string) =>
  z
    .string()
    .optional()
    .describe(`Optional ISO-8601 time with a time zone (Z or +hh:mm), e.g. 2026-04-01T09:00:00Z: ${what}`);

/**
 * The memory tools for one end user.
 *
 * ```ts
 * const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });
 * const { text } = await generateText({
 *   model,
 *   tools: createAinsBrainTools(brain, "user-123"),
 *   prompt: "I moved to Tokyo. Where do I live?",
 * });
 * ```
 */
export function createAinsBrainTools(brain: AinsBrain, userId: string, opts: AinsBrainToolsOptions = {}): AinsBrainTools {
  if (!userId) throw new Error("userId is required: the opaque id of the end user whose memory the tools use.");
  const o = (): RequestOptions | undefined => (opts.asUserId ? { asUserId: opts.asUserId } : undefined);

  return {
    remember_fact: tool({
      description:
        "Store what the user said as long-term memory, with when it was said. A newer fact about the same thing replaces the older one; the older one stays in history.",
      inputSchema: z.object({
        text: z.string().min(1).max(32000).describe("The user's statement or update, in their words."),
        occurred_at: time("when the user said it, if not now."),
      }),
      execute: async ({ text, occurred_at }) =>
        brain.retain({ user_id: userId, text, ...(occurred_at ? { occurred_at } : {}) }, o()),
    }),

    recall_facts: tool({
      description:
        "Recall facts about the user that answer a question, best match first, each with the sentence it came from. Pass as_of to ask what was true on a past date.",
      inputSchema: z.object({
        query: z.string().min(1).max(1000).describe("A plain-words question to answer from memory."),
        limit: z.number().int().min(1).max(50).optional().describe("Most facts to return (default 10)."),
        as_of: time("answer as things stood at this time."),
      }),
      execute: async ({ query, limit, as_of }) =>
        brain.recall({ user_id: userId, query, ...(limit ? { limit } : {}), ...(as_of ? { as_of } : {}) }, o()),
    }),

    correct_fact: tool({
      description:
        "Correct a recalled fact by its fact_id. kind 'update': it was true and no longer is (kept in history). kind 'never_true': it was never right (hidden everywhere); use only when the user says so themselves. To store the new value, use remember_fact.",
      inputSchema: z.object({
        fact_id: z.string().min(1).describe("The fact id returned by recall_facts."),
        kind: z.enum(["update", "never_true"]),
        note: z.string().max(2000).optional().describe("Why, in a few words."),
      }),
      execute: async ({ fact_id, kind, note }) =>
        brain.correct({ user_id: userId, fact_id, kind, ...(note ? { note } : {}) }, o()),
    }),

    fact_history: tool({
      description:
        "List every change to one fact, oldest first: recorded, replaced (and by which fact), updated, found never true.",
      inputSchema: z.object({
        fact_id: z.string().min(1).describe("The fact id returned by recall_facts."),
      }),
      execute: async ({ fact_id }) => brain.history(userId, fact_id, o()),
    }),
  };
}
