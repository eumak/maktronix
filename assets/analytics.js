"use strict";
(() => {
  if (location.hostname !== "www.maktronix.ca") return;
  const key = "maktronix-analytics";
  let enabled = false;
  const spendiq = /^\/resources\/subscription-finder(?:\/index\.html|\/)?$/.test(location.pathname);
  // Only the two approved printed QR payloads are eligible for campaign attribution.
  // Do not pass arbitrary URL parameters (especially on SpendIQ) to GA4.
  const landing = location.pathname.replace(/index\.html$/, "").replace(/\/?$/, "/");
  const expectedContent = { "/connect/": "contact_qr", "/small-business/": "services_qr" }[landing];
  const campaign = new URLSearchParams(location.search);
  const approved = { utm_source: "business_card", utm_medium: "print", utm_campaign: "small_business", utm_content: expectedContent };
  const cardCampaign = !!expectedContent && Object.entries(approved).every(([k,v]) => campaign.getAll(k).length === 1 && campaign.get(k) === v);
  const pageLocation = location.origin + location.pathname + (cardCampaign ? "?" + new URLSearchParams(approved).toString() : "");
  let campaignRecorded = false;
  let tagLoaded = false;
  const read = () => {
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  };
  const save = (v) => {
    try {
      localStorage.setItem(key, v);
    } catch {}
  };
  const event = (name, params = {}) => {
    if (enabled) window.gtag("event", name, params);
  };
  function start() {
    if (enabled) return;
    enabled = true;
    window["ga-disable-G-NXSVWPJDH9"] = false;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () {
      dataLayer.push(arguments);
    };
    gtag("js", new Date());
    gtag("config", "G-NXSVWPJDH9", {
      allow_google_signals: false,
      allow_ad_personalization_signals: false,
      page_location: pageLocation,
      ...(cardCampaign ? {
        campaign_source: approved.utm_source,
        campaign_medium: approved.utm_medium,
        campaign_name: approved.utm_campaign,
        campaign_content: approved.utm_content,
      } : {}),
      page_referrer: "",
      ...(spendiq ? { send_page_view: false } : {}),
    });
    if (cardCampaign && !campaignRecorded) {
      campaignRecorded = true;
      event("business_card_landing", { qr_destination: expectedContent });
    }
    if (spendiq) event("page_view", { page_location: location.origin + "/resources/subscription-finder/", page_referrer: "" });
    if (!tagLoaded) {
      tagLoaded = true;
      const s = document.createElement("script");
      s.async = true;
      s.src = "https://www.googletagmanager.com/gtag/js?id=G-NXSVWPJDH9";
      document.head.append(s);
    }
  }
  function stop() {
    enabled = false;
    window["ga-disable-G-NXSVWPJDH9"] = true;
  }
  const panel = document.createElement("div");
  panel.className = "analytics-panel";
  panel.setAttribute("role", "region");
  panel.setAttribute("aria-label", "Analytics preferences");
  const message = document.createElement("p");
  message.textContent =
    "Allow optional analytics to help improve this website?";
  panel.append(message);
  for (const [label, value] of [
    ["Allow analytics", "yes"],
    ["Decline", "no"],
  ]) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "btn btn-outline-primary me-2";
    b.textContent = label;
    b.onclick = () => {
      save(value);
      if (value === "yes") start();
      else stop();
      panel.hidden = true;
      settings.focus();
    };
    panel.append(b);
  }
  const settings = document.createElement("button");
  settings.type = "button";
  settings.className = "btn btn-sm btn-outline-light ms-3";
  settings.textContent = "Analytics settings";
  settings.onclick = () => {
    panel.hidden = false;
    panel.querySelector("button").focus();
  };
  document.querySelector("footer .container").append(settings);
  document.body.append(panel);
  panel.hidden = read() !== null;
  if (read() === "yes") start();
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[data-conversion]");
    if (a) event(a.dataset.conversion);
  });
  document.addEventListener("submit", (e) => {
    if (e.target.id === "contact-form") {
      event("contact_submit_attempt");
      try {
        sessionStorage.setItem("maktronix-contact-pending", String(Date.now()));
      } catch {}
    }
  });
  if (location.pathname.replace(/\/$/, "") === "/thank-you") {
    try {
      const t = Number(sessionStorage.getItem("maktronix-contact-pending"));
      sessionStorage.removeItem("maktronix-contact-pending");
      if (t && Date.now() - t < 1800000)
        event("generate_lead", { method: "contact_form_return" });
    } catch {}
  }
  if (spendiq) {
    const allowed = new Set(["spendiq_analysis_start", "spendiq_analysis_complete", "spendiq_demo_used", "spendiq_report_download"]);
    document.addEventListener("maktronix:spendiq", (e) => {
      if (allowed.has(e.detail)) event(e.detail);
    });
  } else {
    document.addEventListener("maktronix:tool-success", (e) =>
      event("tool_complete", { tool: e.detail }),
    );
  }
})();
