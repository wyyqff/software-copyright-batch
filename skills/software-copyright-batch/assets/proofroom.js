(() => {
  "use strict";
  const editor = document.querySelector(".pr-editor");
  if (!editor) return;
  const one = (s) => editor.querySelector(s);
  const all = (s) => [...editor.querySelectorAll(s)];
  const original = JSON.parse(editor.dataset.baseline);
  const save = one("[data-save]");
  const alert = one("[data-alert]");
  const named = all("[data-sample]");
  const inks = all("[data-ink]");
  const sliders = all("[data-value]");
  const pairs = all("[data-pair]");
  const demo = document.querySelector(".pr-window");
  const root = demo || document.documentElement;
  let current = {...original};

  function light(color) {
    const c = color.slice(1).match(/../g).map(x => parseInt(x, 16) / 255);
    const [r, g, b] = c.map(t => t <= .04045 ? t / 12.92 : ((t + .055) / 1.055) ** 2.4);
    return r * .2126 + g * .7152 + b * .0722;
  }
  function show() {
    let problems = [];
    for (const [key, val] of Object.entries(current)) {
      const value = key === "font" ? '"' + val + '"' : typeof val === "number" ? val + "px" : val;
      root.style.setProperty("--scb-" + key.replaceAll("_", "-"), value);
    }
    for (const item of named) {
      const preset = JSON.parse(item.dataset.sample);
      item.setAttribute("aria-pressed", Object.keys(preset).every(k => preset[k] === current[k]));
    }
    for (const input of inks) input.value = current[input.dataset.ink];
    for (const input of sliders) {
      input.value = current[input.dataset.value];
      input.nextElementSibling.value = input.value;
    }
    for (const pair of pairs) {
      const [a,b] = pair.dataset.pair.split(" ").map(k => light(current[k]));
      const contrast = (Math.max(a,b)+.05) / (Math.min(a,b)+.05);
      const fail = contrast < Number(pair.dataset.limit);
      pair.toggleAttribute("data-fail", fail);
      pair.querySelector("b").textContent = contrast.toFixed(2) + "∶1" + (fail ? " 未达标" : "");
      if (fail) problems.push(pair.firstElementChild.textContent);
    }
    one("[data-contrast]").textContent = problems.length ? problems.length+" 组对比不足" : "四组对比合格";
    const message = [];
    if (current.size > current.line) message.push("行高不能小于字号。");
    if (problems.length) message.push(problems.join("、")+"对比不足，请调深浅后再导出。");
    alert.hidden = !message.length;
    alert.textContent = message.join("");
    save.disabled = !!message.length;
  }
  function select(v) {
    current = {...v};
    const active = document.querySelector("#identity");
    if (active) active.checked = true;
    show();
  }
  for (const node of named) node.addEventListener("click", () => select(JSON.parse(node.dataset.sample)));
  for (const node of inks) node.addEventListener("input", () => select({...current,[node.dataset.ink]:node.value.toUpperCase()}));
  for (const node of sliders) node.addEventListener("input", () => select({...current,[node.dataset.value]:Number(node.value)}));
  one("[data-restore]").addEventListener("click", () => select(original));
  save.addEventListener("click", () => {
    if (save.disabled) return;
    const blob = new Blob([JSON.stringify({identity:current}, null, 2)+"\n"], {type:"application/json"});
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = "界面样式.json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 30000);
  });
  show();
  if (!demo) {
    const panel = document.querySelector(".pr-panel > details");
    document.addEventListener("keydown", e => {
      if (panel?.open && e.key === "Escape" && !e.defaultPrevented) {
        panel.open = false;
        panel.querySelector("summary").focus();
      }
    });
    return;
  }

  const byId = id => document.getElementById(id);
  const pages = [...demo.querySelectorAll("[data-page]")];
  const options = [...demo.querySelectorAll("[data-pick]")];
  const reviewed = new Set();
  const log = [];
  const confirm = byId("pr-confirm");
  let index = 0;
  function repaint(message) {
    pages.forEach((item,i) => item.hidden = i !== index);
    options.forEach((item,i) => {
      item.setAttribute("aria-pressed", i === index);
      item.toggleAttribute("data-reviewed",reviewed.has(i));
      item.setAttribute("aria-label",item.dataset.label + (reviewed.has(i) ? " 已核" : " 待核"));
    });
    const entry = options[index].dataset;
    demo.querySelector("[data-name]").textContent = byId("pr-long").checked ? entry.short+" · "+entry.long : entry.short;
    confirm.disabled = reviewed.has(index);
    confirm.lastChild.textContent = confirm.disabled ? "已经核对" : "标为已核";
    byId("pr-undo").disabled = !log.length;
    byId("pr-update").textContent = "已核 "+reviewed.size+" / "+pages.length+"　·　"+message;
  }
  for (const item of options) item.addEventListener("click",() => {
    index = Number(item.dataset.pick);
    repaint("正在查看「"+item.dataset.short+"」。"+(reviewed.has(index)?"这张已核对。":"这张尚未核对。"));
  });
  confirm.addEventListener("click", () => {
    if (reviewed.has(index)) return;
    const fromButton = document.activeElement === confirm;
    reviewed.add(index);
    log.push(index);
    repaint("已标记「"+options[index].dataset.short+"」。其他校样保持原状。");
    if (fromButton) options[index].focus({preventScroll:true});
  });
  byId("pr-undo").addEventListener("click", () => {
    if (!log.length) return;
    const fromButton = document.activeElement === byId("pr-undo");
    index = log.pop();
    reviewed.delete(index);
    repaint("已撤销「"+options[index].dataset.short+"」的核对标记。");
    if (fromButton && !log.length) confirm.focus();
  });
  byId("pr-guides").addEventListener("click",e => {
    const node = e.currentTarget;
    node.setAttribute("aria-pressed",node.getAttribute("aria-pressed")!=="true");
  });
  byId("pr-long").addEventListener("change", () => repaint("应能读到完整标题，主操作可换行并保持可见。"));
  repaint("切换校样，检查选中和完成能否分辨。");
})();
