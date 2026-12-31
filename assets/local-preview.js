"use strict";
// Clean URL links on the live site; make folder links also work when opened from disk.
(() => {
  if (location.protocol === "file:") {
    for (const a of document.querySelectorAll("a[href]")) {
      const href = a.getAttribute("href");
      if (/^(?:[a-z][a-z0-9+.-]*:|\/\/|#|\?)/i.test(href)) continue;
      const match = href.match(/^([^?#]*\/)([?#].*)?$/);
      if (match) a.setAttribute("href", match[1] + "index.html" + (match[2] || ""));
    }
  }
  // A local or staging review must never send a real inquiry.
  const form = document.getElementById("contact-form");
  if (form && (location.protocol !== "https:" || !["www.maktronix.ca", "maktronix.ca"].includes(location.hostname))) {
    form.addEventListener("submit", (event) => event.preventDefault());
    const button = form.querySelector('button[type="submit"]');
    if (button) { button.disabled = true; button.textContent = "Sending disabled in preview"; }
  }
})();
