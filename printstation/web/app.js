// Print station: send a file, show what will print with the chosen options, then print it.

(function () {
  "use strict";

  const $ = (id) => document.getElementById(id);
  const WAIT = 300;                      // ms after a change before the preview is drawn again
  let file = null;                       // {id, kind, pages} from the server
  let timer = null;

  function say(text) { $("message").textContent = text; }

  function options() {
    const values = new URLSearchParams(new FormData($("options")));
    values.set("id", file.id);
    return values;
  }

  async function errorOf(response) {
    try { return (await response.json()).error; } catch (e) { return "Something went wrong (" + response.status + ")."; }
  }

  async function upload(chosen) {
    say("Sending " + chosen.name + "…");
    $("print").disabled = true;
    const response = await fetch("upload", { method: "POST", body: chosen });
    if (!response.ok) { say(await errorOf(response)); return; }
    file = await response.json();
    $("options").reset();
    $("pages-box").hidden = file.pages < 2;
    $("page-count").textContent = "(" + file.pages + ")";
    $("options").hidden = $("paper").hidden = $("print-box").hidden = false;
    preview();
  }

  async function preview() {
    $("paper").classList.add("loading");
    const response = await fetch("preview.png?" + options());
    $("paper").classList.remove("loading");
    if (!response.ok) { say(await errorOf(response)); $("print").disabled = true; return; }
    const old = $("preview").src;
    $("preview").src = URL.createObjectURL(await response.blob());
    if (old) URL.revokeObjectURL(old);
    say(file.pages > 10 ? "The preview shows the first 10 pages." : "");
    $("print").disabled = false;
  }

  async function print() {
    $("print").disabled = true;
    say("Printing…");
    const response = await fetch("print", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.fromEntries(options())),
    });
    say(response.ok ? (await response.json()).message : await errorOf(response));
    $("print").disabled = false;
  }

  $("file").onchange = () => { if ($("file").files[0]) upload($("file").files[0]); };
  $("options").oninput = () => { clearTimeout(timer); timer = setTimeout(preview, WAIT); };
  $("options").onsubmit = (event) => event.preventDefault();
  $("print").onclick = print;
})();
