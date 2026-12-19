// My News — reads data/index.json (list of days), then data/YYYY-MM-DD.json, and builds the page.
// The day comes from the address: /?date=2026-11-30. Without it, the newest day is shown.

(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);

  async function getJSON(url) {
    const response = await fetch(url, { cache: "no-cache" });
    if (!response.ok) throw new Error(url + ": " + response.status);
    return response.json();
  }

  // Dates are shown as DD/MM/YYYY. The files and addresses keep YYYY-MM-DD.
  function formatDate(iso) {
    const [y, m, d] = iso.split("-");
    return d + "/" + m + "/" + y;
  }

  function formatTime(iso) {
    if (!iso) return "";
    const date = new Date(iso);
    return isNaN(date) ? "" : date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  // Only http(s) links are allowed, never javascript: or other schemes.
  function safeUrl(url) {
    try {
      const parsed = new URL(url);
      return parsed.protocol === "http:" || parsed.protocol === "https:" ? parsed.href : null;
    } catch (e) {
      return null;
    }
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;   // textContent: never inject HTML from the feeds
    return node;
  }

  function renderArticle(article) {
    const li = el("li");
    li.lang = article.language || "";

    const line = el("div", "headline");
    const href = safeUrl(article.url);
    const title = href ? el("a", "", article.title) : el("span", "", article.title);
    if (href) {
      title.href = href;
      title.target = "_blank";
      title.rel = "noopener noreferrer";
    }
    line.append(title);

    const meta = [article.feed, formatTime(article.published)].filter(Boolean).join(" · ");
    line.append(el("span", "meta", meta));
    li.append(line);

    if (article.summary) li.append(el("p", "standfirst", article.summary));
    return li;
  }

  function articleList(articles) {
    const list = el("ul", "articles");
    articles.forEach((a) => list.append(renderArticle(a)));
    return list;
  }

  // The printed stories first, the rest folded away.
  function splitTop(source) {
    return [source.articles.filter((a) => a.top), source.articles.filter((a) => !a.top)];
  }

  function renderSource(source) {
    const section = el("section");
    section.lang = source.language || "";
    section.append(el("h2", "", source.source_name));

    if (!source.articles.length) {
      section.append(el("p", "message", "Nothing collected from this source today."));
      return section;
    }
    const [top, more] = splitTop(source);
    section.append(articleList(top));
    if (more.length) {
      const details = el("details", "more");
      details.append(el("summary", "", "More from " + source.source_name + " (" + more.length + ")"));
      details.append(articleList(more));
      section.append(details);
    }
    return section;
  }

  function setNav(days, current) {
    const i = days.findIndex((d) => d.date === current);
    const link = (button, day) => {
      if (day) {
        button.href = "?date=" + day.date;
        button.removeAttribute("aria-disabled");
      } else {
        button.removeAttribute("href");
        button.setAttribute("aria-disabled", "true");
      }
    };
    link($("newer"), days[i - 1]);   // days are newest first
    link($("older"), days[i + 1]);

    const select = $("day-select");
    select.replaceChildren(...days.map((d) => {
      const option = el("option", "", formatDate(d.date) + " (" + d.article_count + ")");
      option.value = d.date;
      option.selected = d.date === current;
      return option;
    }));
    select.onchange = () => { location.search = "?date=" + select.value; };
  }

  function showMessage(text) {
    $("message").textContent = text;
    $("message").hidden = false;
  }

  async function main() {
    let days;
    try {
      days = (await getJSON("data/index.json")).days || [];
    } catch (e) {
      showMessage("No news yet. Run the collector first.");
      return;
    }
    if (!days.length) { showMessage("No news yet. Run the collector first."); return; }

    const wanted = new URLSearchParams(location.search).get("date");
    const current = days.some((d) => d.date === wanted) ? wanted : days[0].date;
    setNav(days, current);

    try {
      const doc = await getJSON("data/" + current + ".json");
      $("date").textContent = formatDate(current);
      document.title = "My News · " + formatDate(current);
      const topCount = doc.sources.reduce((sum, s) => sum + splitTop(s)[0].length, 0);
      const names = doc.sources.map((s) => s.source_name);
      const from = names.length > 1 ? names.slice(0, -1).join(", ") + " and " + names.at(-1) : names.join("");
      $("count").textContent = topCount + " top " + (topCount === 1 ? "story" : "stories") + " from " + from;
      $("news").replaceChildren(...doc.sources.map(renderSource));
    } catch (e) {
      showMessage("Couldn't load the news for " + current + ".");
    }
  }

  main();
})();
