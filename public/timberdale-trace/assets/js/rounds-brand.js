/* Timberdale Trace settings for the Daily Rounds app (same app as Kirby Gate's).
   Demo mode: sample data that lives only in this browser. Staff must be signed
   in to the Team Portal first. */
(function () {
  "use strict";
  var home = location.pathname.replace(/[^/]*$/, "");          // .../rounds/
  var base = home.replace(/rounds\/$/, "");                     // site root (works under /timberdale-trace/)
  var s = null;
  try { s = sessionStorage.getItem("tt.session") || localStorage.getItem("tt.session"); } catch (e) {}
  if (!s) { location.replace(base + "team/?next=rounds"); return; }
  window.DEMO_BRAND = {
    storageKey: "tt-rounds-demo",
    staffDomain: "@staff.timberdaletrace.com",
    leaderName: "Ezzy (owner)",
    homePath: home,
    brand: { product: "Daily Rounds", facility: "Timberdale Trace", facilityShort: "Timberdale Trace",
             address: "334 & 364 Cedardale Dr SE, Owatonna, MN 55060", fileSlug: "timberdale-trace-daily-rounds" }
  };
})();
