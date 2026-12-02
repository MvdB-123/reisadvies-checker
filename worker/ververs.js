// Cloudflare Worker "reisadvies-relay" (knop ververs): de knop 'Ververs dit land' op de site.
//
// De site (GitHub Pages) vraagt hier: POST /?land=LB. De Worker start dan de GitHub-workflow
// "Reisadviezen ophalen en publiceren" met invoer land=LB. De GitHub-sleutel staat alleen hier, als geheim
// (Settings > Variables and Secrets > GITHUB_TOKEN), nooit in de site.
// Bescherming: alleen geldige landcodes, alleen verzoeken van de site, en per land hooguit eens per 10 minuten.

const REPO = "MvdB-123/reisadvies-checker";
const WORKFLOW = "site.yml";
const SITE = "https://mvdb-123.github.io";
const WACHT_SECONDEN = 10 * 60;

function antwoord(status, data) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Access-Control-Allow-Origin": SITE,
      "Access-Control-Allow-Methods": "POST, OPTIONS",
    },
  });
}

async function startRonde(env, inputs) {
  return fetch(`https://api.github.com/repos/${REPO}/actions/workflows/${WORKFLOW}/dispatches`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "User-Agent": "reisadvies-ververs",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ ref: "main", inputs }),
  });
}

export default {
  // Elke ochtend (Cron Trigger in Cloudflare, bv. "23 6 * * *" = 7:23 in de winter): volledige ronde met melding.
  async scheduled(event, env, ctx) {
    ctx.waitUntil(startRonde(env, { melding: true }));
  },

  async fetch(request, env) {
    if (request.method === "OPTIONS") return antwoord(204, {});
    if (request.method !== "POST") return antwoord(405, { bericht: "Alleen POST." });
    const herkomst = request.headers.get("Origin") || "";
    if (herkomst !== SITE) return antwoord(403, { bericht: "Alleen vanaf de site." });
    const land = (new URL(request.url).searchParams.get("land") || "").toUpperCase();
    if (!/^[A-Z]{2}(-[A-Z]{2})?$/.test(land)) return antwoord(400, { bericht: "Geen geldige landcode." });
    if (!env.GITHUB_TOKEN) return antwoord(500, { bericht: "De Worker heeft geen GitHub-sleutel." });

    // Hooguit eens per 10 minuten per land (geheugen van Cloudflare op deze locatie).
    const cache = caches.default;
    const sleutel = new Request(`https://ververs.local/${land}`);
    if (await cache.match(sleutel)) {
      return antwoord(429, { bericht: "Dit land is net al ververst of wordt nu ververst. Probeer het over 10 minuten opnieuw." });
    }

    const r = await startRonde(env, { land, melding: false });
    if (r.status !== 204) {
      return antwoord(502, { bericht: `GitHub weigerde het verzoek (${r.status}).` });
    }
    await cache.put(sleutel, new Response("1", { headers: { "Cache-Control": `max-age=${WACHT_SECONDEN}` } }));
    return antwoord(200, { bericht: "Verversen gestart." });
  },
};
