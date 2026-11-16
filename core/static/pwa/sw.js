/* Service worker Fiori Uniti — cachează DOAR fișierele statice (/static/: CSS, JS, fonturi, iconițe).
 *
 * NU cachează: paginile (HTML cu date personale: dashboard, invitații, RSVP, galerie), răspunsurile API,
 * media (R2 / /media/), nimic de pe alte domenii. Pentru acestea service worker-ul nu interceptează cererea:
 * browserul merge direct la rețea, ca fără PWA.
 * Fișierele din /static/ au hash în nume (ManifestStaticFilesStorage), deci cache-first e sigur.
 */
const VERSIUNE = 'fiori-static-v1';
const MAX_INTRARI = 150;

self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (e) => {
  e.waitUntil((async () => {
    for (const nume of await caches.keys()) {
      if (nume !== VERSIUNE) await caches.delete(nume);
    }
    await self.clients.claim();
  })());
});

function eStatic(cerere) {
  if (cerere.method !== 'GET') return false;
  const url = new URL(cerere.url);
  return url.origin === self.location.origin && url.pathname.startsWith('/static/');
}

async function limiteaza(cache) {
  const chei = await cache.keys();
  for (const cheie of chei.slice(0, Math.max(0, chei.length - MAX_INTRARI))) await cache.delete(cheie);
}

self.addEventListener('fetch', (e) => {
  if (!eStatic(e.request)) return;  // orice altceva: rețea, fără cache
  e.respondWith((async () => {
    const cache = await caches.open(VERSIUNE);
    const gasit = await cache.match(e.request);
    if (gasit) return gasit;
    const raspuns = await fetch(e.request);
    if (raspuns.ok && raspuns.type === 'basic') {
      await cache.put(e.request, raspuns.clone());
      limiteaza(cache);
    }
    return raspuns;
  })());
});
