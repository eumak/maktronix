"use strict";
// Runtime clock values use the visitor's local date. Editorial dates remain static.
(() => {
  function refreshClock() {
    const now = new Date();
    const year = now.getFullYear();
    document.querySelectorAll("[data-copyright-year]").forEach(element => {
      element.textContent = String(year);
    });
    const date = new Intl.DateTimeFormat(undefined, {year:"numeric", month:"long", day:"numeric"}).format(now);
    const localISO = [year, String(now.getMonth()+1).padStart(2,"0"), String(now.getDate()).padStart(2,"0")].join("-");
    document.querySelectorAll("[data-current-date]").forEach(element => {
      element.textContent = date;
      if (element.tagName === "TIME") element.setAttribute("datetime", localISO);
    });
  }
  refreshClock();
  document.addEventListener("visibilitychange", () => {
    if (!document.hidden) refreshClock();
  });
})();
