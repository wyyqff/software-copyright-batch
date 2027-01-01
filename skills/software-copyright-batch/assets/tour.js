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
    const [key, platform] = (location.hash.slice(1) || "sequence").split("/");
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

  // The optional pilot uses the same fixed 11/5 example as journey.lesson.
  // Keep first-time setup, each opening and each record separately priced.
  const bench = select("jp-bench"), expand = select("jp-expand");
  document.querySelector("#pilot .jp-bottom").before(bench);
  bench.hidden = false;
  function showBatches() {
    select("jp-extra").hidden = !expand.checked;
    if (!expand.checked) return;
    const write = (id, value) => { select("jp-" + id).textContent = value; };
    const inside = 5n + (select("jp-read").checked ? 0n : 4n)
                     + (select("jp-write").checked ? 0n : 3n);
    write("unit", inside);
    const sizes = select("jp-sizes").value.split(/[,，]/).map(s => s.trim());
    const positive = sizes.every(n => /^\d+$/.test(n) && BigInt(n) > 0n);
    const fields = [...bench.querySelectorAll(".jp-pricing input")];
    const flags = [positive, ...fields.map(el => /^\d+$/.test(el.value.trim()))];
    [select("jp-sizes"), ...fields].forEach((el, i) => {
      if (flags[i]) el.removeAttribute("aria-invalid");
      else el.setAttribute("aria-invalid", "true");
    });
    select("jp-output").hidden = flags.includes(false);
    if (flags.includes(false)) {
      write("alert", positive ? "配置和开工步数请填零或正整数。" :
        "每批笔数须为正整数，用逗号分隔，例如 2,1。");
      return;
    }
    write("alert", "");
    // Use integer arithmetic even when the product of valid counts exceeds 2^53.
    const [oldSetup, newSetup, oldOpen, newOpen] = fields.map(el => BigInt(el.value));
    const count = BigInt(sizes.length);
    const batches = sizes.map(n => BigInt(n));
    const uses = batches.reduce((a, b) => a + b);
    const oldTotal = oldSetup + count * oldOpen + uses * 11n;
    const newTotal = newSetup + count * newOpen + uses * inside;
    const delta = oldTotal - newTotal;
    const later = batches.slice(1).reduce((a, b) => a < b ? a : b, uses);
    write("volume", count + " 批，共 " + uses + " 笔");
    write("balance", delta > 0n ? "净省 " + delta + " 步" :
      delta < 0n ? "多 " + (-delta) + " 步" : "步数相同");
    select("jp-balance").classList.toggle("jp-loss", delta <= 0n);
    write("first-before", oldSetup + oldOpen + 11n);
    write("first-after", newSetup + newOpen + inside);
    select("jp-later").hidden = count === 1n;
    write("small", "后续最小批 " + later + " 笔");
    write("next-before", oldOpen + later * 11n);
    write("next-after", newOpen + later * inside);
    write("sum-before", oldTotal);
    write("sum-after", newTotal);
    const available = oldTotal - newSetup - 1n;
    // BigInt division truncates toward zero. The Python threshold rounds down.
    const allowed = available < 0n ? (available - uses + 1n) / uses : available / uses;
    const limit = allowed < 8n ? allowed : 8n;
    const budget = oldTotal - newSetup - uses * inside - 1n;
    let tip;
    if (delta <= 0n && inside <= 8n && budget >= 0n) {
      tip = "保持单笔操作不变，每批开工要从 " + newOpen + " 步减至最多 " + (budget / count) + " 步。";
    } else if (limit < inside) {
      tip = "每笔还需减少 " + (inside - limit) + " 步。先复核取数、交还和配置成本。";
    } else if (count > 1n && oldOpen + later * 11n <= newOpen + later * inside) {
      tip = "最小后续批次单独不省步骤。试试保留上批设置，减少重新开工的动作。";
    } else if (count === 1n && newSetup + newOpen - oldSetup - oldOpen >= 11n - inside) {
      const first = (newSetup + newOpen - oldSetup - oldOpen) / (11n - inside) + 1n;
      tip = "第 " + first + " 笔才开始有净节省。核实同一人会不会处理到这一笔。";
    } else {
      tip = "单笔和合计都达标。每笔再多 " + (limit - inside + 1n) + " 步就会失去预定优势。";
    }
    write("guidance", tip);
  }
  for (const field of [select("jp-read"), select("jp-write"), ...bench.querySelectorAll("input")]) {
    field.addEventListener("input", showBatches);
  }
  showBatches();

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
