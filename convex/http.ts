import { httpRouter } from "convex/server";
import { httpAction } from "./_generated/server";
import { api } from "./_generated/api";

const http = httpRouter();

const HTML = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Event Agent</title>
  <style>
    :root { --bg:#0b0f19; --card:#121826; --border:#232c43; --text:#e6ecf5; --muted:#8fa1bf; --accent:#6366f1; }
    * { box-sizing:border-box; }
    body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; background:var(--bg); color:var(--text); }
    .wrap { max-width:960px; margin:0 auto; padding:28px 20px 60px; }
    h1 { margin:0 0 6px; font-size:1.6rem; }
    .sub { color:var(--muted); font-size:0.9rem; margin-bottom:20px; }
    .panel,.card { background:var(--card); border:1px solid var(--border); border-radius:12px; padding:16px; margin-bottom:14px; }
    .card.conflict { border-color:#f59e0b; }
    form { display:grid; grid-template-columns:2fr 2fr 1.5fr auto; gap:10px; }
    @media (max-width:760px){ form { grid-template-columns:1fr; } }
    input,select,button { font:inherit; border-radius:8px; border:1px solid var(--border); padding:9px 11px; background:#0d1322; color:var(--text); }
    button { cursor:pointer; background:var(--accent); border-color:var(--accent); color:#fff; font-weight:600; }
    button.sec { background:transparent; border-color:var(--border); }
    .badges { display:flex; gap:6px; flex-wrap:wrap; margin:8px 0; }
    .badge { font-size:0.74rem; padding:2px 8px; border-radius:6px; background:#1c253d; color:#c7d2fe; text-transform:uppercase; }
    .badge.conflict { background:rgba(245,158,11,.2); color:#fcd34d; }
    .badge.rsvped { background:rgba(34,197,94,.2); color:#86efac; }
    .actions { display:flex; gap:8px; flex-wrap:wrap; margin-top:10px; }
    .toast { color:#86efac; font-size:0.85rem; margin-top:8px; min-height:1.2em; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>Event Agent</h1>
    <div class="sub">Hosted on Convex · Anchor Browser · Groq / Gemini · Supermemory · Treg · Sentry</div>
    <div class="panel">
      <form id="addForm">
        <input id="title" placeholder="Event title" required />
        <input id="url" placeholder="https://lu.ma/..., meetup.com/..., eventbrite.com/..." required />
        <input id="start" type="datetime-local" required />
        <button type="submit">Add / Merge</button>
      </form>
      <div class="toast" id="toast"></div>
    </div>
    <div id="events"></div>
  </div>
  <script>
    const fmt = (s) => new Date(s).toLocaleString([], { weekday:"short", month:"short", day:"numeric", hour:"2-digit", minute:"2-digit" });
    async function load() {
      const res = await fetch("/api/events");
      const data = await res.json();
      document.getElementById("events").innerHTML = data.events.map(ev => \`
        <div class="card \${ev.conflicts.length ? 'conflict' : ''}">
          <strong>\${ev.title}</strong>
          <div style="color:#8fa1bf;font-size:.86rem">\${fmt(ev.startTime)} – \${fmt(ev.endTime)}\${ev.location ? ' · ' + ev.location : ''}</div>
          <div class="badges">
            <span class="badge">\${ev.primaryPlatform}</span>
            <span class="badge \${ev.status==='rsvped'?'rsvped':''}">\${ev.status}</span>
            \${ev.isPaid ? '<span class="badge conflict">Paid</span>' : ''}
            \${ev.conflicts.length ? '<span class="badge conflict">Double-booked</span>' : ''}
          </div>
          <div class="actions">
            <button onclick="act('\${ev._id}','rsvp')">RSVP</button>
            <button class="sec" onclick="act('\${ev._id}','waitlist')">Waitlist</button>
            <button class="sec" onclick="act('\${ev._id}','cancel')">Cancel</button>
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
      document.getElementById("toast").textContent = d.merged ? "Merged into existing event!" : "Added event!";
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
