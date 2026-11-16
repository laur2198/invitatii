// Înregistrează service worker-ul (doar statice în cache — vezi /sw.js). Fără suport: nimic.
if ('serviceWorker' in navigator) {
  window.addEventListener('load', function () {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(function () {});
  });
}
