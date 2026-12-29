// search-first: 搜过=本机探针 mcptoon-probe（Cloudflare DO SQLite） 候选=无 结论=自建 理由=mcptoon 专属计数接口，探针已验证同一写法
// mcptoon panel update/count endpoint.
//
// POST /v1/ping   {install_id, version, platform, arch, lang} -> {ok, manifest}
// GET  /v1/stats  Authorization: Bearer <STATS_TOKEN>         -> counts
// GET  /v1/manifest                                           -> release panel manifest
//
// install_id is a random UUID4 hex generated locally by the client; nothing
// identifies a person or machine. Rows are deduplicated per (day, install_id).

import { DurableObject } from "cloudflare:workers";

const REPO = "activeing123/mcptoon";
const MANIFEST_URL = `https://github.com/${REPO}/releases/latest/download/panel-manifest.json`;
const ID_RE = /^[0-9a-f]{32}$/;
const FIELD_MAX = 32;

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
    },
  });
}

function shortStr(v) {
  return typeof v === "string" ? v.slice(0, FIELD_MAX) : "";
}

export class Counter extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    const sql = ctx.storage.sql;
    sql.exec(
      `CREATE TABLE IF NOT EXISTS pings (
        day TEXT NOT NULL,
        install_id TEXT NOT NULL,
        version TEXT NOT NULL DEFAULT '',
        platform TEXT NOT NULL DEFAULT '',
        arch TEXT NOT NULL DEFAULT '',
        lang TEXT NOT NULL DEFAULT '',
        PRIMARY KEY (day, install_id)
      )`,
    );
    sql.exec(
      `CREATE TABLE IF NOT EXISTS installs (
        install_id TEXT PRIMARY KEY,
        first_seen TEXT NOT NULL,
        last_seen TEXT NOT NULL,
        version TEXT NOT NULL DEFAULT '',
        platform TEXT NOT NULL DEFAULT '',
        arch TEXT NOT NULL DEFAULT '',
        lang TEXT NOT NULL DEFAULT ''
      )`,
    );
  }

  async fetch(request) {
    const url = new URL(request.url);
    const sql = this.ctx.storage.sql;

    if (url.pathname === "/ping") {
      const p = await request.json();
      const day = new Date().toISOString().slice(0, 10);
      sql.exec(
        `INSERT OR IGNORE INTO pings (day, install_id, version, platform, arch, lang)
         VALUES (?, ?, ?, ?, ?, ?)`,
        day, p.install_id, p.version, p.platform, p.arch, p.lang,
      );
      sql.exec(
        `INSERT INTO installs (install_id, first_seen, last_seen, version, platform, arch, lang)
         VALUES (?, ?, ?, ?, ?, ?, ?)
         ON CONFLICT(install_id) DO UPDATE SET
           last_seen = excluded.last_seen,
           version = excluded.version,
           platform = excluded.platform,
           arch = excluded.arch,
           lang = excluded.lang`,
        p.install_id, day, day, p.version, p.platform, p.arch, p.lang,
      );
      return json({ ok: true, day });
    }

    if (url.pathname === "/stats") {
      const total = [...sql.exec("SELECT COUNT(*) AS n FROM installs")][0].n;
      const active30 = [...sql.exec(
        "SELECT COUNT(*) AS n FROM installs WHERE last_seen >= date('now', '-30 day')",
      )][0].n;
      const versions = [...sql.exec(
        `SELECT version, COUNT(*) AS n FROM installs
         WHERE last_seen >= date('now', '-30 day')
         GROUP BY version ORDER BY n DESC`,
      )].map((r) => ({ version: r.version, count: r.n }));
      const longTerm = [...sql.exec(
        `SELECT COUNT(*) AS n FROM (
           SELECT install_id, COUNT(DISTINCT strftime('%Y-%W', day)) AS weeks
           FROM pings
           WHERE day >= date('now', '-56 day')
           GROUP BY install_id
           HAVING weeks >= 4
         )`,
      )][0].n;
      const daily = [...sql.exec(
        `SELECT day, COUNT(*) AS n FROM pings
         WHERE day >= date('now', '-14 day')
         GROUP BY day ORDER BY day`,
      )].map((r) => ({ day: r.day, count: r.n }));
      return json({
        ok: true,
        total,
        active_30d: active30,
        long_term: longTerm,
        versions,
        daily,
      });
    }

    return json({ ok: false, error: "not found" }, 404);
  }
}

async function getManifest() {
  const cacheKey = new Request("https://mcptoon-manifest-cache.internal/panel-manifest.json");
  try {
    const cache = caches.default;
    const cached = await cache.match(cacheKey);
    if (cached) return await cached.json();
    const r = await fetch(MANIFEST_URL, {
      headers: { "user-agent": "mcptoon-panel-api" },
    });
    if (!r.ok) return null;
    const data = await r.json();
    try {
      await cache.put(
        cacheKey,
        new Response(JSON.stringify(data), {
          headers: {
            "content-type": "application/json",
            "cache-control": "max-age=600",
          },
        }),
      );
    } catch {
      // cache is best-effort
    }
    return data;
  } catch {
    return null;
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname === "/" && request.method === "GET") {
      return json({ ok: true, service: "mcptoon-panel-api" });
    }

    if (url.pathname === "/v1/manifest" && request.method === "GET") {
      return json({ ok: true, manifest: await getManifest() });
    }

    if (url.pathname === "/v1/ping" && request.method === "POST") {
      let body;
      try {
        body = await request.json();
      } catch {
        return json({ ok: false, error: "invalid json" }, 400);
      }
      const installId = String(body.install_id || "").toLowerCase();
      if (!ID_RE.test(installId)) {
        return json({ ok: false, error: "invalid install_id" }, 400);
      }
      const payload = {
        install_id: installId,
        version: shortStr(body.version),
        platform: shortStr(body.platform),
        arch: shortStr(body.arch),
        lang: shortStr(body.lang),
      };
      try {
        const stub = env.COUNTER.get(env.COUNTER.idFromName("global"));
        const res = await stub.fetch("https://counter/ping", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(payload),
        });
        if (!res.ok) return json({ ok: false, error: "counter unavailable" }, 502);
      } catch {
        return json({ ok: false, error: "counter unavailable" }, 502);
      }
      return json({ ok: true, manifest: await getManifest() });
    }

    if (url.pathname === "/v1/stats" && request.method === "GET") {
      const auth = request.headers.get("authorization") || "";
      if (!env.STATS_TOKEN || auth !== `Bearer ${env.STATS_TOKEN}`) {
        return json({ ok: false, error: "unauthorized" }, 401);
      }
      try {
        const stub = env.COUNTER.get(env.COUNTER.idFromName("global"));
        return await stub.fetch("https://counter/stats");
      } catch {
        return json({ ok: false, error: "counter unavailable" }, 502);
      }
    }

    return json({ ok: false, error: "not found" }, 404);
  },
};
