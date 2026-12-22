/* ============================================================
   f-keys.com visit counter: all time, bots included.
   F-Keys Creative LLC | f-keys.com
   ------------------------------------------------------------
   What it counts: every GET of the home page document, from
   anyone or anything, including crawlers that never run
   JavaScript. It is counted here, in the Worker that already
   sits in front of the site, not by a script in the page, so a
   bot cannot slip past it.

   "All time" means since the counter went live. The day it
   started is stored with the number and shown beside it. There
   is no honest way to count the visits before that day.

   Storage: one Durable Object with SQLite storage, one row. A
   Durable Object handles one request at a time, so two visits
   at once both count.
   ============================================================ */

var HOME = /^\/(index\.html)?$/;

/* The object. One instance, named "all-time". */
export class VisitCounter {
  constructor(state) {
    this.sql = state.storage.sql;
    this.sql.exec(
      "CREATE TABLE IF NOT EXISTS visits (" +
      "id INTEGER PRIMARY KEY CHECK (id = 1), " +
      "n INTEGER NOT NULL, since TEXT NOT NULL)");
    this.sql.exec(
      "INSERT OR IGNORE INTO visits (id, n, since) VALUES (1, 0, date('now'))");
  }

  async fetch(request) {
    var path = new URL(request.url).pathname;
    if (path === "/hit") {
      this.sql.exec("UPDATE visits SET n = n + 1 WHERE id = 1");
    }
    var row = this.sql.exec("SELECT n, since FROM visits WHERE id = 1").one();
    return new Response(JSON.stringify({ count: row.n, since: row.since }), {
      headers: { "Content-Type": "application/json; charset=utf-8" }
    });
  }
}

function counter(env) {
  return env.VISITS.get(env.VISITS.idFromName("all-time"));
}

/* Counts and returns nothing. waitUntil lets the page go out first. */
export function countVisit(request, env, ctx) {
  if (!env || !env.VISITS || !ctx) { return; }
  if (request.method !== "GET") { return; }
  var url = new URL(request.url);
  if (!HOME.test(url.pathname)) { return; }
  ctx.waitUntil(
    counter(env).fetch("https://counter/hit")
      .catch(function () { /* a failed count must never break the page */ })
  );
}

/* The number and the day it started. Never cached, never counted. */
export async function visitsResponse(env) {
  var headers = {
    "Content-Type": "application/json; charset=utf-8",
    "Cache-Control": "no-store",
    "Access-Control-Allow-Origin": "*"
  };
  if (!env || !env.VISITS) {
    return new Response(JSON.stringify({ error: "counter_not_configured" }),
                        { status: 503, headers: headers });
  }
  try {
    var read = await counter(env).fetch("https://counter/read");
    return new Response(await read.text(), { status: 200, headers: headers });
  } catch (e) {
    return new Response(JSON.stringify({ error: "counter_unavailable" }),
                        { status: 503, headers: headers });
  }
}
