// Cookie notice shown when a visitor first enters the site (templates/base.html, #cookie-notice).
// The choice is kept in localStorage "kg_consent" ("granted" or "denied") and sent to Google
// Consent Mode v2; the Google tag in base.html reads the same key before it loads, so a visitor
// who declined is never tracked on later pages. A Global Privacy Control signal counts as a
// decline until the visitor chooses otherwise. "Cookie Settings" in the footer reopens it.
(function () {
  "use strict";
  var box = document.getElementById("cookie-notice");
  // Pages built with "analytics: no" have no Google tag and set no cookies: no notice needed.
  if (!box || typeof window.gtag !== "function") {
    var link = document.querySelector("[data-cookie-settings]");
    if (link && box) link.parentNode.style.display = "none";
    return;
  }
  var KEY = "kg_consent";
  function stored() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function remember(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }

  // Remove Google Analytics / Ads cookies already set on this site (first-party only).
  function clearTrackingCookies() {
    var host = location.hostname.replace(/^www\./, "");
    document.cookie.split(";").forEach(function (c) {
      var name = c.split("=")[0].trim();
      if (!/^(_ga|_gid|_gat|_gcl_|_gac_|FPID|FPLC)/.test(name)) return;
      [location.hostname, "." + host, ""].forEach(function (d) {
        document.cookie = name + "=; Max-Age=0; path=/" + (d ? "; domain=" + d : "");
      });
    });
  }

  function apply(v) {
    window.gtag("consent", "update", {
      ad_storage: v, ad_user_data: v, ad_personalization: v, analytics_storage: v
    });
    if (v === "denied") { window.gtag("set", "ads_data_redaction", true); clearTrackingCookies(); }
  }

  function show() {
    box.hidden = false;
    document.body.classList.add("has-cookie-notice");
  }
  function hide() {
    box.hidden = true;
    document.body.classList.remove("has-cookie-notice");
  }

  box.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-consent]");
    if (!btn) return;
    var v = btn.getAttribute("data-consent") === "granted" ? "granted" : "denied";
    remember(v);
    apply(v);
    hide();
    // Counted only when analytics was allowed (it is sent after the update above).
    if (v === "granted") window.gtag("event", "cookie_consent", { event_category: "privacy", choice: v });
  });

  document.addEventListener("click", function (e) {
    var a = e.target.closest("[data-cookie-settings]");
    if (!a) return;
    e.preventDefault();
    show();
    var first = box.querySelector("[data-consent]");
    if (first) first.focus();
  });

  if (!stored()) show();
})();
