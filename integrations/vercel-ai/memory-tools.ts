import { AinsBrain } from "ains-brain";
import { tool } from "ai";
import { z } from "zod";

/**
 * Drop-in AINS Brain memory tools for the Vercel AI SDK (`generateText` / `streamText`).
 *
 * Example:
 *   const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });
 *   const result = await generateText({
 *     model,
 *     tools: createAinsBrainTools(brain, "user-123"),
 *     prompt: "Remember that I moved to Sydney and tell me where I live.",
 *   });
 */
export function createAinsBrainTools(brain: AinsBrain, userId: string, opts?: { asUserId?: string }) {
  const callOpts = opts?.asUserId ? { asUserId: opts.asUserId } : undefined;
  return {
    remember_fact: tool({
      description:
        "Store what the user said as dated, sourced long-term memory. Newer facts automatically supersede older ones while preserving history.",
      parameters: z.object({
        text: z.string().min(1).max(32000).describe("Verbatim user statement or update to retain."),
        occurred_at: z
          .string()
          .optional()
          .describe("Optional ISO-8601 timestamp with timezone offset or Z (e.g. 2026-04-01T09:00:00Z)."),
      }),
      execute: async ({ text, occurred_at }) =>
        brain.retain({ user_id: userId, text, ...(occurred_at ? { occurred_at } : {}) }, callOpts),
    }),

    recall_facts: tool({
      description:
        "Recall dated facts about the user that answer a question, with verbatim source_text. Pass as_of for point-in-time historical queries.",
      parameters: z.object({
        query: z.string().min(1).max(1000).describe("Natural-language question to answer from memory."),
        limit: z.number().int().min(1).max(50).optional().describe("Max facts to return (default 10)."),
        as_of: z
          .string()
          .optional()
          .describe("Optional ISO-8601 timestamp with timezone to query what held on a past date."),
      }),
      execute: async ({ query, limit, as_of }) =>
        brain.recall({ user_id: userId, query, ...(limit ? { limit } : {}), ...(as_of ? { as_of } : {}) }, callOpts),
    }),

    correct_fact: tool({
      description:
        "Correct a recalled fact by fact_id: use 'update' when it was true and no longer is, or 'never_true' when it was never right.",
      parameters: z.object({
        fact_id: z.string().min(1).describe("The fact id returned by recall_facts."),
        kind: z.enum(["update", "never_true"]),
        note: z.string().max(2000).optional(),
      }),
      execute: async ({ fact_id, kind, note }) =>
        brain.correct({ user_id: userId, fact_id, kind, ...(note ? { note } : {}) }, callOpts),
    }),
  };
}
