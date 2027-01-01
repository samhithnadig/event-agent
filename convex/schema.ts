import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";

export default defineSchema({
  events: defineTable({
    title: v.string(),
    description: v.optional(v.string()),
    startTime: v.string(),
    endTime: v.string(),
    location: v.optional(v.string()),
    status: v.string(), // saved | rsvped | waitlist | cancelled
    isPaid: v.boolean(),
    primaryUrl: v.string(),
    primaryPlatform: v.string(),
  }),
  runs: defineTable({
    runId: v.number(),
    eventId: v.number(),
    eventTitle: v.string(),
    action: v.string(),
    backend: v.string(),
    status: v.string(),
    summary: v.string(),
    createdAt: v.number(),
  }),
});
