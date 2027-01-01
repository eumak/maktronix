"use strict";
(() => {
  const production = location.hostname === "www.maktronix.ca";
  // Explicit local visual preview only. Never load GA4 or persist consent here.
  const preview = !production
    && (location.protocol === "file:" || ["localhost", "127.0.0.1"].includes(location.hostname))
    && new URLSearchParams(location.search).get("preview-consent") === "1";
  if (!production && !preview) return;
  const key = "maktronix-analytics";
  let enabled = false;
  const spendiq = /^\/resources\/subscription-finder(?:\/index\.html|\/)?$/.test(location.pathname);
  // Preserve approved printed cards and explicitly registered marketing campaigns.
  // Never forward arbitrary query parameters, referrer paths, or user-provided identifiers.
  const landing = location.pathname.replace(/index\.html$/, "").replace(/\/?$/, "/");
  const expectedContent = { "/connect/": "contact_qr", "/small-business/": "services_qr" }[landing];
  const campaign = new URLSearchParams(location.search);
  const approved = { utm_source: "business_card", utm_medium: "print", utm_campaign: "small_business", utm_content: expectedContent };
  const cardCampaign = !!expectedContent && Object.entries(approved).every(([k,v]) => campaign.getAll(k).length === 1 && campaign.get(k) === v);
  // Register additional campaign names/content here before publishing their links.
  const channels = {
    linkedin: ["organic_social", "paid_social"],
    facebook: ["organic_social", "paid_social"],
    instagram: ["organic_social", "paid_social"],
    google: ["cpc"], newsletter: ["email"], press: ["pr"],
    directory: ["referral"], partner: ["referral"],
  };
  const campaigns = new Set(["maktronix_launch", "small_business", "erp", "sentinel", "regtech", "consulting", "insights", "resources"]);
  const contents = new Set(["homepage", "service_page", "article", "post", "profile", "newsletter", "press_release", "listing", "banner", "text_ad"]);
  const single = k => campaign.getAll(k).length === 1 ? campaign.get(k) : null;
  const source = single("utm_source"), medium = single("utm_medium"), name = single("utm_campaign"), content = single("utm_content");
  const marketingCampaign = !spendiq && Object.hasOwn(channels, source) && channels[source].includes(medium)
      && campaigns.has(name) && (!campaign.has("utm_content") || contents.has(content));
  const attributed = cardCampaign ? approved : marketingCampaign ? {
    utm_source: source, utm_medium: medium, utm_campaign: name,
    ...(content ? { utm_content: content } : {}),
  } : null;
  const pageLocation = location.origin + location.pathname + (attributed ? "?" + new URLSearchParams(attributed).toString() : "");
  // External origin only; Google can distinguish referral/search domains without paths or query values.
  // SpendIQ deliberately carries no referrer or campaign data.
  let pageReferrer = "";
  if (!spendiq) {
    try {
      const ref = new URL(document.referrer);
      if (["https:", "http:"].includes(ref.protocol) && ref.origin !== location.origin) pageReferrer = ref.origin + "/";
    } catch {}
  }
  let campaignRecorded = false;
  let tagLoaded = false;
  const read = () => {
    if (!production) return null;
    try {
      return localStorage.getItem(key);
    } catch {
      return null;
    }
  };
  const save = (v) => {
    if (!production) return;
    try {
      localStorage.setItem(key, v);
    } catch {}
  };
  const event = (name, params = {}) => {
    if (enabled) window.gtag("event", name, params);
  };
  function start() {
    if (!production || enabled) return;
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
      ...(attributed ? {
        campaign_source: attributed.utm_source,
        campaign_medium: attributed.utm_medium,
        campaign_name: attributed.utm_campaign,
        ...(attributed.utm_content ? { campaign_content: attributed.utm_content } : {}),
      } : {}),
      page_referrer: pageReferrer,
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
    if (production) window["ga-disable-G-NXSVWPJDH9"] = true;
  }
  // The panel is a non-modal region. Both choices have equal prominence.
  const panel = document.createElement("section");
  panel.id = "analytics-preferences";
  panel.className = "analytics-panel";
  panel.setAttribute("role", "region");
  panel.setAttribute("aria-labelledby", "analytics-preferences-title");
  panel.setAttribute("aria-describedby", "analytics-preferences-description");

  const title = document.createElement("h2");
  title.id = "analytics-preferences-title";
  title.textContent = "Your privacy matters";
  const message = document.createElement("p");
  message.id = "analytics-preferences-description";
  message.textContent = "Optional analytics help us understand how our website is used and improve your experience. You can decline and continue using the site.";
  const privacy = document.createElement("a");
  privacy.className = "analytics-privacy-link";
  privacy.href = document.querySelector("footer .footer-links a")?.getAttribute?.("href") || "/privacy/";
  privacy.textContent = "Privacy notice";
  const actions = document.createElement("div");
  actions.className = "analytics-actions";
  panel.append(title, message, privacy, actions);

  const settings = document.createElement("button");
  settings.type = "button";
  settings.className = "analytics-settings-link";
  settings.textContent = "Analytics settings";
  settings.setAttribute("aria-controls", panel.id);
  let openedFromSettings = false;
  function setOpen(open) {
    panel.hidden = !open;
    settings.setAttribute("aria-expanded", String(open));
  }

  for (const [label, value] of [["Decline", "no"], ["Allow analytics", "yes"]]) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "analytics-choice";
    button.textContent = label;
    button.onclick = () => {
      save(value);
      if (value === "yes") start();
      else stop();
      setOpen(false);
      // Return focus to the initiating control only when reopening from it;
      // otherwise keep the visitor in their current section.
      if (openedFromSettings) settings.focus({ preventScroll: true });
      else document.getElementById("main")?.focus({ preventScroll: true });
      openedFromSettings = false;
    };
    actions.append(button);
  }
  settings.onclick = () => {
    openedFromSettings = true;
    setOpen(true);
    actions.querySelector("button")?.focus({ preventScroll: true });
  };
  const footerLinks = document.querySelector("footer .footer-links");
  if (footerLinks) footerLinks.append(settings);
  document.body.append(panel);
  const preference = read();
  setOpen(preference !== "yes" && preference !== "no");
  if (preference === "yes") start();
  if (!production) return;
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[data-conversion]");
    if (a) event(a.dataset.conversion);
  });
  document.addEventListener("submit", (e) => {
    if (enabled && e.target.id === "contact-form") {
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
