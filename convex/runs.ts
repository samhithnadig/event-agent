import { mutation, query } from "./_generated/server";
import { v } from "convex/values";

export const record = mutation({
  args: {
    runId: v.number(),
    eventId: v.number(),
    eventTitle: v.string(),
    action: v.string(),
    backend: v.string(),
    status: v.string(),
    summary: v.string(),
  },
  handler: async (ctx, args) => {
    return await ctx.db.insert("runs", {
      ...args,
      createdAt: Date.now(),
    });
  },
});

export const listRecent = query({
  args: {},
  handler: async (ctx) => {
    return await ctx.db.query("runs").order("desc").take(25);
  },
});
