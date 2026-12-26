// Counts visitors and presses of the Apply button. Only totals per day are kept: no address, cookie or name.
const KINDS = ["visitor", "visit", "apply"];
const today = () => new Date(Date.now() + 6 * 36e5).toISOString().slice(0, 10); // the date in Dhaka
const TABLE = "CREATE TABLE IF NOT EXISTS counts (day TEXT, what TEXT, n INTEGER NOT NULL, PRIMARY KEY (day, what))";

async function totals(db) {
  const { results } = await db.prepare("SELECT what, SUM(n) AS total, SUM(CASE WHEN day = ?1 THEN n ELSE 0 END) AS today FROM counts GROUP BY what").bind(today()).all();
  const out = Object.fromEntries(KINDS.map((k) => [k, { total: 0, today: 0 }]));
  for (const r of results) out[r.what] = { total: r.total, today: r.today };
  return out;
}

const reply = (data, status = 200) => Response.json(data, { status, headers: { "Cache-Control": "no-store" } });

export async function onRequest({ request, env }) {
  if (!env.DB) return reply({ error: "off" }, 503);
  try {
    if (request.method === "POST") {
      if (request.headers.get("Origin") !== new URL(request.url).origin) return reply({ error: "origin" }, 403);
      const text = (await request.text()).slice(0, 100);
      const add = KINDS.filter((k) => text.split(",").includes(k));
      if (!add.length) return reply({ error: "nothing to count" }, 400);
      await env.DB.prepare(TABLE).run();
      await env.DB.batch(add.map((k) => env.DB.prepare("INSERT INTO counts VALUES (?1, ?2, 1) ON CONFLICT (day, what) DO UPDATE SET n = n + 1").bind(today(), k)));
    } else if (request.method !== "GET") return reply({ error: "method" }, 405);
    return reply(await totals(env.DB));
  } catch (e) {
    return reply({ error: "busy" }, 503);
  }
}
