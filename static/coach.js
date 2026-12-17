// Floating coach chat: opens a panel and sends questions to /coach/api/ask/
(function () {
  const root = document.querySelector(".coach");
  if (!root) return;
  const fab = root.querySelector(".coach-fab");
  const panel = root.querySelector(".coach-panel");
  const log = root.querySelector(".coach-log");
  const form = root.querySelector(".coach-form");
  const input = form.querySelector('input[name="q"]');
  const send = form.querySelector("button");
  const history = [];
  const tokenInput = form.querySelector('input[name="csrfmiddlewaretoken"]');
  const csrf = () => decodeURIComponent((document.cookie.match(/(?:^|; )csrftoken=([^;]+)/) || [])[1] || "")
    || (tokenInput ? tokenInput.value : "");

  function setOpen(open) {
    panel.hidden = !open;
    root.classList.toggle("is-open", open);
    fab.setAttribute("aria-expanded", String(open));
    fab.setAttribute("aria-label", open ? "Close coach chat" : "Open coach chat");
    if (open) input.focus();
  }
  fab.addEventListener("click", () => setOpen(panel.hidden));
  root.querySelector(".coach-x").addEventListener("click", () => setOpen(false));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !panel.hidden) setOpen(false); });

  // Safe, tiny markdown: paragraphs, "- " bullets and **bold**. Everything is escaped first.
  function render(text) {
    const esc = (s) => s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    const inline = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    let html = "", list = false;
    for (const raw of text.split(/\n/)) {
      const line = raw.trim();
      const m = line.match(/^(?:[-*•]|\d+[.)])\s+(.*)/);
      if (m) { if (!list) { html += "<ul>"; list = true; } html += "<li>" + inline(m[1]) + "</li>"; continue; }
      if (list) { html += "</ul>"; list = false; }
      if (line) html += "<p>" + inline(line) + "</p>";
    }
    return html + (list ? "</ul>" : "");
  }

  function add(kind, html) {
    const el = document.createElement("div");
    el.className = "coach-msg " + kind;
    el.innerHTML = html;
    log.appendChild(el);
    log.scrollTop = log.scrollHeight;
    return el;
  }

  async function ask(q) {
    q = q.trim();
    if (!q) return;
    const chips = log.querySelector(".coach-chips");
    if (chips) chips.remove();
    add("me", render(q));
    input.value = "";
    send.disabled = input.disabled = true;
    const wait = add("bot", '<span class="coach-dots"><span></span><span></span><span></span></span>');
    try {
      const res = await fetch(root.dataset.url, {
        method: "POST", credentials: "same-origin",
        headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
        body: JSON.stringify({ question: q, history: history.slice(-6) }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || !data.answer) {
        const err = new Error(data.error || "The coach couldn't answer right now.");
        err.signup = data.signup_url;
        throw err;
      }
      let html = render(data.answer);
      if (data.sources && data.sources.length) {
        html += '<div class="coach-src">Based on: ' + data.sources.map((s) => render(s).replace(/<\/?p>/g, "")).join(" · ") + "</div>";
      }
      wait.innerHTML = html;
      history.push({ role: "user", content: q }, { role: "assistant", content: data.answer });
    } catch (err) {
      wait.classList.add("err");
      wait.textContent = err.message;
      if (err.signup && err.signup.startsWith("/")) {
        const a = document.createElement("a");
        a.href = err.signup;
        a.textContent = " Create a free account";
        wait.appendChild(a);
      }
    } finally {
      send.disabled = input.disabled = false;
      input.focus();
      log.scrollTop = log.scrollHeight;
    }
  }

  form.addEventListener("submit", (e) => { e.preventDefault(); ask(input.value); });
  log.addEventListener("click", (e) => {
    const b = e.target.closest(".coach-chips button");
    if (b) ask(b.textContent);
  });
})();
