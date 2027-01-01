import { httpRouter } from "convex/server";
import { httpAction } from "./_generated/server";
import { api } from "./_generated/api";

const http = httpRouter();

const HTML = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Catch-Up — every event in one list</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@600;700&display=swap" rel="stylesheet">
  <style>
    :root {
      --bg: #9fd8f4;
      --ink: #062238;
      --soft: #1f4e73;
      --line: #06223826;
      --card: #ffffff;
      --field: #ffffff;
      --yellow: #ffd91f;
      --red: #0062cc;
      --red-deep: #004999;
      --ok: #16a34a;
      --side: max(20px, 5vw);
    }
    @media (prefers-color-scheme: dark) {
      :root {
        --bg: #07263d;
        --ink: #dff4ff;
        --soft: #96c7e6;
        --line: #dff4ff2e;
        --card: #0c3654;
        --field: #041826;
      }
    }
    * { box-sizing: border-box; min-width: 0; }
    body {
      margin: 0;
      background: var(--bg);
      color: var(--ink);
      font: 450 1rem/1.55 "Inter", system-ui, -apple-system, sans-serif;
      min-height: 100svh;
      display: flex;
      flex-direction: column;
    }
    header.top {
      padding: 20px var(--side);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 16px;
      flex-wrap: wrap;
      border-bottom: 1px solid var(--line);
    }
    .brand {
      font-size: 1.5rem;
      font-weight: 900;
      font-stretch: 78%;
      letter-spacing: -0.02em;
      text-decoration: none;
      color: var(--ink);
      display: inline-flex;
      align-items: center;
      gap: 10px;
    }
    .brand-dot {
      width: 14px;
      height: 14px;
      border-radius: 999px;
      background: var(--red);
      display: inline-block;
    }
    .stats {
      display: flex;
      gap: 10px;
      flex-wrap: wrap;
      align-items: center;
    }
    .pill {
      padding: 6px 14px;
      border-radius: 999px;
      font-size: 0.85rem;
      font-weight: 700;
      background: var(--card);
      border: 2px solid var(--ink);
      color: var(--ink);
    }
    .pill.warn {
      background: var(--yellow);
      color: #2a0610;
    }
    main {
      flex: 1;
      padding: clamp(32px, 5vw, 64px) var(--side) 72px;
      max-width: 1040px;
      width: 100%;
      margin: 0 auto;
    }
    h1 {
      margin: 0 0 14px;
      font-family: "Space Grotesk", system-ui, sans-serif;
      font-size: clamp(2.4rem, 5.5vw, 4.2rem);
      font-weight: 700;
      line-height: 1.02;
      letter-spacing: -0.03em;
    }
    .lede {
      font-size: 1.12rem;
      color: var(--soft);
      max-width: 58ch;
      margin: 0 0 28px;
      font-weight: 500;
    }
    .oneline {
      background: #ffffff;
      border: 2px solid var(--ink);
      border-radius: 34px;
      padding: 6px;
      display: grid;
      grid-template-columns: 1.4fr 1.6fr 1.1fr auto;
      gap: 6px;
      box-shadow: 0 14px 34px -14px #2a061066;
      margin-bottom: 14px;
    }
    @media (max-width: 820px) {
      .oneline {
        grid-template-columns: 1fr;
        border-radius: 20px;
        padding: 10px;
      }
    }
    .oneline input {
      border: 0;
      background: transparent;
      color: #2a0610;
      font: inherit;
      font-weight: 500;
      padding: 12px 16px;
      border-radius: 28px;
      outline: none;
    }
    .oneline input::placeholder { color: #743a4b; opacity: 0.85; }
    .btn {
      background: var(--red);
      color: #ffffff;
      border: 0;
      border-radius: 27px;
      padding: 0 24px;
      min-height: 46px;
      font: 600 0.95rem/1 "Inter", system-ui, sans-serif;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      text-decoration: none;
    }
    .btn:hover { background: var(--red-deep); }
    .btn.sec {
      background: transparent;
      color: var(--ink);
      border: 2px solid var(--ink);
    }
    .btn.sec:hover {
      background: var(--ink);
      color: var(--bg);
    }
    .btn.sm {
      min-height: 38px;
      padding: 0 18px;
      font-size: 0.9rem;
    }
    .toast {
      min-height: 1.4em;
      font-weight: 700;
      font-size: 0.95rem;
      color: var(--ink);
      margin-bottom: 24px;
    }
    .grid {
      display: grid;
      gap: 14px;
    }
    .card {
      background: var(--card);
      color: var(--ink);
      border: 2px solid var(--ink);
      border-radius: 18px;
      padding: 20px 22px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 16px;
      flex-wrap: wrap;
    }
    .card.conflict {
      box-shadow: 0 0 0 3px var(--yellow);
    }
    .ev-title {
      margin: 0 0 4px;
      font-family: "Space Grotesk", system-ui, sans-serif;
      font-size: 1.28rem;
      font-weight: 700;
      line-height: 1.2;
      letter-spacing: -0.015em;
    }
    .ev-meta {
      color: var(--soft);
      font-size: 0.94rem;
      font-weight: 550;
    }
    .badges {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 10px;
    }
    .badge {
      font-size: 0.76rem;
      font-weight: 800;
      letter-spacing: 0.03em;
      text-transform: uppercase;
      padding: 3px 10px;
      border-radius: 999px;
      border: 1.5px solid var(--ink);
      background: transparent;
      color: var(--ink);
    }
    .badge.rsvped {
      background: var(--ink);
      color: var(--bg);
    }
    .badge.conflict {
      background: var(--yellow);
      color: #2a0610;
      border-color: #2a0610;
    }
    .badge.paid {
      background: var(--red);
      color: #ffffff;
      border-color: var(--red);
    }
    .actions {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      align-items: center;
    }
    .site-link {
      font-weight: 700;
      font-size: 0.9rem;
      color: var(--ink);
      text-decoration-color: var(--red);
      text-underline-offset: 4px;
      text-decoration-thickness: 2px;
      margin-left: 6px;
    }
    footer.bottom {
      background: #062238;
      color: #9fd8f4;
      padding: 22px var(--side);
      font-size: 0.9rem;
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 12px;
    }
  </style>
</head>
<body>
  <header class="top">
    <a class="brand" href="/"><span class="brand-dot"></span>Catch-Up</a>
    <div class="stats" id="stats"></div>
  </header>

  <main>
    <h1>Every Luma, Meetup &amp; Eventbrite in one list.</h1>
    <p class="lede">Merges duplicates, flags double-bookings, and runs RSVPs through your Anchor Browser desktop. Only pings you for payments, CAPTCHAs, or expired logins.</p>

    <form class="oneline" id="addForm">
      <input id="title" placeholder="Event title" required />
      <input id="url" placeholder="https://lu.ma/..., meetup.com/..., eventbrite.com/..." required />
      <input id="start" type="datetime-local" required />
      <button class="btn" type="submit">Add / Merge</button>
    </form>
    <div class="toast" id="toast"></div>

    <div class="grid" id="events"></div>
  </main>

  <footer class="bottom">
    <span>Catch-Up · BuildBreak Week 3</span>
    <span>Convex · Anchor Browser · Groq / Gemini · Supermemory · Treg · Sentry</span>
  </footer>

  <script>
    const fmt = (s) => new Date(s).toLocaleString([], { weekday:"short", month:"short", day:"numeric", hour:"2-digit", minute:"2-digit" });
    async function load() {
      const res = await fetch("/api/events");
      const data = await res.json();
      const conflictCount = data.events.filter(e => e.conflicts.length > 0).length / 2;
      document.getElementById("stats").innerHTML = \`
        <span class="pill">\${data.events.length} events</span>
        <span class="pill \${conflictCount ? 'warn' : ''}">\${Math.floor(conflictCount)} double-booking\${conflictCount === 1 ? '' : 's'}</span>
      \`;
      document.getElementById("events").innerHTML = data.events.map(ev => \`
        <div class="card \${ev.conflicts.length ? 'conflict' : ''}">
          <div>
            <h3 class="ev-title">\${ev.title}</h3>
            <div class="ev-meta">\${fmt(ev.startTime)} – \${fmt(ev.endTime)}\${ev.location ? ' · ' + ev.location : ''}</div>
            <div class="badges">
              <span class="badge">\${ev.primaryPlatform}</span>
              <span class="badge \${ev.status==='rsvped'?'rsvped':''}">\${ev.status}</span>
              \${ev.isPaid ? '<span class="badge paid">Paid</span>' : ''}
              \${ev.conflicts.length ? '<span class="badge conflict">Double-booked</span>' : ''}
            </div>
          </div>
          <div class="actions">
            <button class="btn sm" onclick="act('\${ev._id}','rsvp')">RSVP</button>
            <button class="btn sm sec" onclick="act('\${ev._id}','waitlist')">Waitlist</button>
            <button class="btn sm sec" onclick="act('\${ev._id}','cancel')">Cancel</button>
            <a class="site-link" href="\${ev.primaryUrl}" target="_blank" rel="noreferrer">Open ↗</a>
          </div>
        </div>
      \`).join("");
    }
    async function act(id, action) {
      const res = await fetch("/api/events/action", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, action }),
      });
      const d = await res.json();
      document.getElementById("toast").textContent = d.summary;
      await load();
    }
    document.getElementById("addForm").onsubmit = async (e) => {
      e.preventDefault();
      const res = await fetch("/api/events", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: document.getElementById("title").value.trim(),
          url: document.getElementById("url").value.trim(),
          startTime: document.getElementById("start").value,
        }),
      });
      const d = await res.json();
      document.getElementById("toast").textContent = d.merged ? "Merged into existing event." : "Added event.";
      e.target.reset();
      await load();
    };
    const d = new Date(Date.now() + 2 * 86400000); d.setMinutes(0,0,0);
    document.getElementById("start").value = d.toISOString().slice(0,16);
    load();
  </script>
</body>
</html>`;

http.route({
  path: "/",
  method: "GET",
  handler: httpAction(async (ctx) => {
    await ctx.runMutation(api.events.seedIfEmpty, {});
    return new Response(HTML, {
      status: 200,
      headers: { "Content-Type": "text/html; charset=utf-8" },
    });
  }),
});

http.route({
  path: "/api/events",
  method: "GET",
  handler: httpAction(async (ctx) => {
    await ctx.runMutation(api.events.seedIfEmpty, {});
    const events = await ctx.runQuery(api.events.list, {});
    const enriched = events.map((a) => {
      const aS = new Date(a.startTime).getTime();
      const aE = new Date(a.endTime).getTime();
      const conflicts = events
        .filter((b) => b._id !== a._id && b.status !== "cancelled" && a.status !== "cancelled")
        .filter((b) => aS < new Date(b.endTime).getTime() && new Date(b.startTime).getTime() < aE)
        .map((b) => b._id);
      return { ...a, conflicts };
    });
    return new Response(JSON.stringify({ events: enriched }), {
      headers: { "Content-Type": "application/json" },
    });
  }),
});

http.route({
  path: "/api/events",
  method: "POST",
  handler: httpAction(async (ctx, req) => {
    const body = await req.json();
    const url = String(body.url || "");
    const platform = url.includes("lu.ma") || url.includes("luma.")
      ? "luma"
      : url.includes("meetup.com")
      ? "meetup"
      : url.includes("eventbrite.")
      ? "eventbrite"
      : "other";
    const start = new Date(body.startTime);
    const end = new Date(start.getTime() + 2 * 3600000);
    const res = await ctx.runMutation(api.events.addOrMerge, {
      title: String(body.title || "Untitled Event"),
      primaryUrl: url,
      primaryPlatform: platform,
      startTime: start.toISOString(),
      endTime: end.toISOString(),
    });
    return new Response(JSON.stringify(res), {
      headers: { "Content-Type": "application/json" },
    });
  }),
});

http.route({
  path: "/api/events/action",
  method: "POST",
  handler: httpAction(async (ctx, req) => {
    const body = await req.json();
    const statusMap: Record<string, string> = {
      rsvp: "rsvped",
      cancel: "cancelled",
      waitlist: "waitlist",
    };
    const nextStatus = statusMap[body.action] || "saved";
    await ctx.runMutation(api.events.setStatus, { id: body.id, status: nextStatus });
    return new Response(
      JSON.stringify({ ok: true, status: nextStatus, summary: `Executed '${body.action}' and updated status to '${nextStatus}'.` }),
      { headers: { "Content-Type": "application/json" } }
    );
  }),
});

export default http;
