(() => {
  "use strict";
  // A bookmark records the public lesson and target, never a local path or a prompt.
  const goals = [...document.querySelectorAll('.chapters input[name="scope"]')];
  const modes = [...document.querySelectorAll(".chapter-title input")];
  const slug = (el) => el.id.slice("scope-".length);
  const tabs = [...document.querySelectorAll(".sections a")];
  const panels = [...document.querySelectorAll(".sheet")];
  const select = (id) => document.getElementById(id);
  function recall() {
    const [key, platform] = (location.hash.slice(1) || "review").split("/");
    const goal = goals.find((el) => slug(el) === key);
    const dest = goal ? "guide" : panels.find((item) => item.id === key)?.id || "review";
    if (goal) {
      goal.checked = true;
      const choice = modes.find((el) => el.name === key + "-platform" && el.value === platform);
      if (choice) choice.checked = true;
    }
    for (const pane of panels) pane.classList.toggle("current", pane.id === dest);
    for (const a of tabs) {
      if (a.dataset.section === dest) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
    document.body.dataset.ready = "true";
    window.scrollTo(0,0);
  }
  function bookmark() {
    const key = slug(goals.find((el) => el.checked));
    const mode = modes.find((el) => el.name === key + "-platform" && el.checked);
    location.hash = key + (mode ? "/" + mode.value : "");
  }
  for (const input of [...goals, ...modes]) input.addEventListener("change", bookmark);
  window.addEventListener("hashchange", recall);
  recall();

  // This local exercise never touches project state. Work in centimetres and fen.
  const metres = select("meters"), undo = select("undo-width"), status = select("field-status");
  const applied = [0];
  function showPrice() {
    const cm = applied.at(-1);
    select("last-width").textContent = String(cm / 100);
    select("charged").textContent = String((900 - cm) / 100);
    const amount = (v) => (v > 0 ? "+" : "") + v.toLocaleString("zh-CN", {maximumFractionDigits:2}) + " 元";
    select("price").textContent = amount((135000 - 450 * cm) / 100);
    select("sum").textContent = amount((111000 - 450 * cm) / 100);
    undo.disabled = applied.length === 1;
  }
  function apply() {
    const raw = metres.value.trim();
    if (!/^\d+(?:\.\d{1,2})?$/.test(raw) || Number(raw) > 9) {
      metres.setAttribute("aria-invalid","true");
      status.textContent = "门洞宽度须为 0 至 9 米，最多两位小数。当前结果仍按上一次计算。";
      return;
    }
    metres.removeAttribute("aria-invalid");
    const cm = Math.round(Number(raw)*100);
    if (applied.at(-1) === cm) {
      status.textContent = "和上次宽度相同，核价未变。";
      return;
    }
    applied.push(cm);
    showPrice();
    status.textContent = "已按 " + cm / 100 + " 米门洞重新核价。其余五项保持不变。";
  }
  undo.addEventListener("click", () => {
    if (applied.length === 1) return;
    applied.pop();
    metres.value = String(applied.at(-1) / 100);
    metres.removeAttribute("aria-invalid");
    showPrice();
    status.textContent = "已撤销，门洞宽度恢复为 " + metres.value + " 米。";
  });
  select("apply-width").addEventListener("click", apply);
  metres.addEventListener("keydown", (e) => {
    if (!e.isComposing && e.key === "Enter") apply();
  });
  metres.addEventListener("input", () => {
    metres.removeAttribute("aria-invalid");
    status.textContent = "尚未应用。可输入 0 至 9 米，最多两位小数。";
  });
  const index = JSON.parse(select("reading").content.textContent);
  const q = select("query"), pub = select("publication"), subject = select("subject");
  let page = 0;
  function draw() {
    const terms = q.value.trim().toLowerCase().split(/\s+/);
    let hits = index.rows.filter(([topic,source,title]) =>
      (!subject.value || subject.value === topic) && (!pub.value || pub.value === source) &&
      terms.every(word => [title,source,topic].join(" ").toLowerCase().includes(word)));
    const guide = subject.value || (hits.length && hits.every(x=>x[0] === hits[0][0]) && hits[0][0]);
    select("suggestion").textContent = guide ? index.topics[guide].join(" ") : "";
    const pageCount = Math.ceil(hits.length / 10);
    select("matches").textContent = hits.length ? hits.length + " 条结果　·　第 " + (page + 1) + " / " + pageCount + " 页" :
      "没有匹配项。试试更短的关键词，或取消筛选。";
    select("prev").disabled = page === 0;
    select("next").disabled = page + 1 >= pageCount;
    const list = select("papers");
    list.replaceChildren();
    for (const [topic,source,title,url] of hits.slice(10 * page,10 * (page + 1))) {
      const item = document.createElement("a");
      item.href = url; item.target = "_blank"; item.rel = "noopener noreferrer";
      for (const [tag, text] of [["span",topic],["b",title],["span",source],["i","↗"]]) {
        const node = document.createElement(tag);
        node.textContent = text;
        item.append(node);
      }
      list.append(item);
    }
  }
  for (const field of [pub,subject,q]) field.addEventListener("input", () => {page = 0; draw()});
  select("prev").addEventListener("click", () => {page--;draw()});
  select("next").addEventListener("click", () => {page++;draw()});
  draw();

  // Only a click on the example writes to the clipboard. Nothing reads it.
  for (const button of document.querySelectorAll(".copy")) {
    button.hidden = false;
    const box = button.closest(".request");
    const note = box.querySelector("[role=status]");
    const line = box.querySelector(".text");
    let clear;
    button.addEventListener("click", async () => {
      clearTimeout(clear);
      try {
        await navigator.clipboard.writeText(line.textContent);
        note.textContent = "已复制。使用前按实际情况替换示例。";
      } catch {
        const range = document.createRange();
        range.selectNodeContents(line);
        const selection = document.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        note.textContent = "浏览器未允许自动复制。文字已选中，请使用复制快捷键。";
      }
      clear = setTimeout(() => {
        note.textContent = "";
      }, 4500);
    });
  }
})();
