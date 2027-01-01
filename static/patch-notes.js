// Opens the patch notes once per person per version on this device, and again from the footer.
(function () {
  var box = document.getElementById("patch-notes");
  var opener = document.getElementById("notes-open");
  if (!box || !opener || typeof box.showModal !== "function") return;
  var key = box.dataset.seenKey, version = box.dataset.version;

  function seen() {
    // Storage can be blocked (private browsing): then don't open by itself, or it would on every page
    try { return localStorage.getItem(key) === version; } catch (e) { return true; }
  }
  function markSeen() {
    try { localStorage.setItem(key, version); } catch (e) {}
  }
  box.addEventListener("close", markSeen);
  // "close" comes a moment late, so leaving the page right after "Got it" could miss it
  box.querySelector("form").addEventListener("submit", markSeen);
  opener.addEventListener("click", function () { box.showModal(); });
  if ("news" in box.dataset && !seen()) box.showModal();
})();
