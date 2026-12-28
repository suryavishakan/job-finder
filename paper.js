/* Draws the resume in the same look as the original (Latin Modern, ruled headings, right-aligned dates). */
(function () {
  const esc = s => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const md = s => esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>");
  const list = a => (a && a.length) ? "<ul>" + a.map(b => "<li>" + md(b) + "</li>").join("") + "</ul>" : "";
  const row = (l, r, cls) => `<div class="row head"><div>${l}</div><div class="${cls || "r"}">${r}</div></div>`;
  const sec = (title, body) => body ? `<div class="sec"><h2>${esc(title)}</h2>${body}</div>` : "";

  function contact(parts, links) {
    return (parts || []).map(p => {
      const t = String(p), k = t.toLowerCase();
      const url = k === "linkedin" ? links.linkedin : k === "github" ? links.github
        : /@/.test(t) ? "mailto:" + t : "";
      return url && /^(https:\/\/|mailto:)/.test(url) ? `<a href="${esc(url)}">${esc(t)}</a>` : esc(t);
    }).join(" | ");
  }

  window.resumeHTML = function (d, links) {
    links = links || {};
    let h = `<div class="name">${esc(d.name)}</div><div class="contact">${contact(d.contact, links)}</div>`;
    h += sec("Summary", d.summary ? `<p>${md(d.summary)}</p>` : "");
    h += sec("Experience", (d.experience || []).map(e =>
      row(`<b>${md(e.title)}</b> | <i>${md(e.org)}</i>`, esc(e.dates)) + list(e.bullets)).join(""));
    h += sec("Technical Skills", (d.skills && d.skills.length) ?
      `<div class="skills">${d.skills.map(s => `<b>${md(s.label)}:</b><span>${md(s.items)}</span>`).join("")}</div>` : "");
    h += sec("Projects", (d.projects || []).map(p => row(`<b>${md(p.name)}</b>`, esc(p.tech), "tech") + list(p.bullets)).join(""));
    h += sec("Research", (d.research || []).map(p => row(`<b>${md(p.name)}</b>`, esc(p.tech), "tech") + list(p.bullets)).join(""));
    h += sec("Education & Certifications", (d.education || []).map(e =>
      row(`<b>${md(e.degree)}</b> | <i>${md(e.school)}</i>`, esc(e.dates)) +
      ((e.extras && e.extras.length) ? `<div class="extras">${e.extras.map(x => `<span>${md(x)}</span>`).join("")}</div>` : "")).join(""));
    return h;
  };

  // Shrinks the font a little at a time until everything fits on one letter page.
  window.renderResume = function (el, d, links) {
    el.classList.add("paper");
    el.innerHTML = window.resumeHTML(d, links);
    let fs = 9.9;
    el.style.setProperty("--fs", fs + "pt");
    while (el.scrollHeight > 11 * 96 + 1 && fs > 8) { fs -= 0.1; el.style.setProperty("--fs", fs.toFixed(1) + "pt"); }
    return el.scrollHeight <= 11 * 96 + 1;   // false = still too long, trim the content
  };
})();
