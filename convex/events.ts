import { mutation, query } from "./_generated/server";
import { v } from "convex/values";

export const list = query({
  args: {},
  handler: async (ctx) => {
    return await ctx.db.query("events").collect();
  },
});

export const addOrMerge = mutation({
  args: {
    title: v.string(),
    primaryUrl: v.string(),
    primaryPlatform: v.string(),
    startTime: v.string(),
    endTime: v.string(),
    location: v.optional(v.string()),
    isPaid: v.optional(v.boolean()),
  },
  handler: async (ctx, args) => {
    const existing = await ctx.db.query("events").collect();
    const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9\s]/g, " ").replace(/\s+/g, " ").trim();
    const targetTitle = norm(args.title);
    const targetStart = new Date(args.startTime).getTime();

    for (const ev of existing) {
      const sameUrl = ev.primaryUrl === args.primaryUrl;
      const closeTime = Math.abs(new Date(ev.startTime).getTime() - targetStart) <= 90 * 60 * 1000;
      const evTitle = norm(ev.title);
      const similarTitle = evTitle === targetTitle || evTitle.includes(targetTitle) || targetTitle.includes(evTitle);
      if (sameUrl || (closeTime && similarTitle)) {
        return { merged: true, id: ev._id, title: ev.title };
      }
    }

    const id = await ctx.db.insert("events", {
      title: args.title,
      description: "",
      startTime: args.startTime,
      endTime: args.endTime,
      location: args.location ?? "",
      status: "saved",
      isPaid: args.isPaid ?? false,
      primaryUrl: args.primaryUrl,
      primaryPlatform: args.primaryPlatform,
    });
    return { merged: false, id, title: args.title };
  },
});

export const setStatus = mutation({
  args: { id: v.id("events"), status: v.string() },
  handler: async (ctx, args) => {
    await ctx.db.patch(args.id, { status: args.status });
  },
});

export const seedIfEmpty = mutation({
  args: {},
  handler: async (ctx) => {
    const existing = await ctx.db.query("events").take(1);
    if (existing.length > 0) return { seeded: false };

    const base = new Date(Date.now() + 2 * 86400000);
    base.setMinutes(0, 0, 0);
    const iso = (offsetHours: number) => new Date(base.getTime() + offsetHours * 3600000).toISOString();

    await ctx.db.insert("events", {
      title: "AI Builders Demo Night",
      description: "Lightning demos from local agent builders (merged Luma + Meetup).",
      startTime: iso(0),
      endTime: iso(2),
      location: "SoMa Hub, SF",
      status: "saved",
      isPaid: false,
      primaryUrl: "https://lu.ma/ai-builders-demo-night",
      primaryPlatform: "luma",
    });
    await ctx.db.insert("events", {
      title: "Cloud Run & FastAPI Workshop",
      description: "Overlaps with Demo Night to demonstrate double-booking detection.",
      startTime: iso(1),
      endTime: iso(3),
      location: "Downtown Tech Loft",
      status: "rsvped",
      isPaid: false,
      primaryUrl: "https://www.eventbrite.com/e/cloud-run-fastapi-workshop",
      primaryPlatform: "eventbrite",
    });
    await ctx.db.insert("events", {
      title: "Founders Dinner — Paid Ticket",
      description: "Tests human-in-the-loop payment pause.",
      startTime: iso(26),
      endTime: iso(28),
      location: "Mission Bistro",
      status: "saved",
      isPaid: true,
      primaryUrl: "https://lu.ma/founders-dinner-paid",
      primaryPlatform: "luma",
    });
    return { seeded: true };
  },
});
