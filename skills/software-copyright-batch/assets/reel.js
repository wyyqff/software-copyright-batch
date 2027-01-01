// The index is built from checked, already linked local images. No file picker,
// network, clipboard, browser storage or project-controlled code is involved.
(() => {
  "use strict";
  const get = (name) => document.getElementById("reel-" + name);
  const dialog = document.querySelector(".reel");
  if (!dialog || !dialog.showModal) return;

  const all = [...document.querySelectorAll(".views > section")];
  const list = dialog.querySelector(".reel-index");
  const view = dialog.querySelector(".reel-screen");
  const surface = view.querySelector(".reel-image");
  const status = dialog.querySelector(".reel-status");
  let frames,
    chosen,
    slot,
    reference,
    showing,
    origin,
    full = false,
    revision = 0;
  const noHints = () => document.getElementById("story")?.checked;
  const label = (row) => row.querySelector("h2 b").textContent;
  const title = (row) =>
    noHints() ? "画面 " + label(row) : row.querySelector("h2 span").textContent;
  const caption = (row) =>
    noHints()
      ? ""
      : [
          row.querySelector(".phase")?.textContent,
          row.querySelector(".jobs")?.textContent,
        ]
          .filter(Boolean)
          .join(" · ");
  const source = (row) => row.querySelectorAll("figure a")[slot];
  function note(message) {
    status.textContent = message;
  }
  function pose() {
    const row = showing ? reference : frames[chosen];
    get("scene").textContent =
      (showing ? "参照 " : "") + label(row) + "　" + title(row);
    get("summary").textContent = caption(row);
    get("peek").textContent = showing
      ? "回到当前"
      : reference
        ? "对照第 " + label(reference) + " 幕"
        : "切到参照";
    get("peek").setAttribute("aria-pressed", String(showing));
    surface.classList.toggle("show-reference", showing);
    note(
      showing
        ? "正在看参照图。再在图上按空格回到当前画面。"
        : reference === row
          ? "已固定参照图。选择另一幕，聚焦图片后用空格往返对照。"
          : reference
            ? "在图上按空格往返查看同位置。参照图只在当前窗口尺寸下生效。"
            : "用左右方向键切换，按 Esc 返回。固定一帧后可在相同尺寸下对照。",
    );
  }
  function imageFor(row) {
    const img = new Image();
    img.className = "frame";
    img.alt = "画面 " + label(row);
    img.src = source(row).href;
    return img;
  }
  async function paint() {
    const id = ++revision;
    const row = frames[chosen];
    const count = frames.length;
    showing = false;
    get("number").textContent = chosen + 1 + " / " + count;
    get("width").hidden = row.querySelectorAll("figure").length < 2;
    get("width").textContent = slot === 0 ? "切到窄窗" : "切到标准窗";
    get("back").disabled = chosen === 0;
    get("next").disabled = chosen + 1 === count;
    get("peek").disabled = true;
    get("pin").disabled = count < 2;
    get("pin").textContent = reference === row ? "取消参照" : "设为参照";
    for (const [j, button] of [...list.children].entries()) {
      button.setAttribute("aria-current", String(j === chosen));
      button.classList.toggle("pinned", frames[j] === reference);
      if (j === chosen)
        button.scrollIntoView({ block: "nearest", inline: "nearest" });
    }
    pose();
    // Remove the previous frame immediately. A failed image must never appear
    // to belong to the new heading while a slower load finishes.
    surface.replaceChildren();
    surface.classList.remove("paired");
    const main = imageFor(row);
    try {
      await main.decode();
    } catch {
      if (id === revision)
        note("截图读取失败。请返回目录，核对原件与工作区路径。");
      return;
    }
    if (id !== revision) return;
    surface.append(main);
    if (!reference || reference === row) return;
    const pinned = imageFor(reference);
    try {
      await pinned.decode();
    } catch {
      if (id === revision) note("参照图无法打开，请先核对原图。");
      return;
    }
    if (id !== revision) return;
    if (
      pinned.naturalWidth !== main.naturalWidth ||
      pinned.naturalHeight !== main.naturalHeight
    ) {
      note("两图像素尺寸不同。仍可逐帧查看，请改选相同尺寸的参照图。");
      return;
    }
    pinned.classList.add("reference");
    surface.append(pinned);
    surface.classList.add("paired");
    get("peek").disabled = false;
  }
  function select(i) {
    if (i < 0 || i >= frames.length) return;
    chosen = i;
    paint();
  }
  function open(row, button) {
    origin = button;
    frames = all.filter((section) => section.getClientRects().length > 0);
    if (!frames.length) return;
    slot = document.getElementById("compact")?.checked ? 1 : 0;
    reference = null;
    full = false;
    view.classList.remove("full");
    get("scale").setAttribute("aria-pressed", "false");
    list.replaceChildren();
    frames.forEach((frame, i) => {
      const key = document.createElement("button");
      key.type = "button";
      const mark = document.createElement("b");
      mark.textContent = label(frame);
      const name = document.createElement("span");
      name.textContent = noHints() ? "画面" : title(frame);
      const small = document.createElement("small");
      small.textContent = caption(frame);
      if (small.textContent) name.append(small);
      key.append(mark, name);
      key.onclick = () => select(i);
      list.append(key);
    });
    dialog.showModal();
    select(Math.max(0, frames.indexOf(row)));
  }
  if (!all.length) return;
  for (const section of all) {
    const button = document.createElement("button");
    button.className = "btn enter-frame";
    button.type = "button";
    button.textContent = "放大核对";
    button.setAttribute("aria-label", "放大核对第 " + label(section) + " 幕");
    button.onclick = () => open(section, button);
    section.querySelector("h2").append(button);
  }
  get("open").hidden = false;
  get("open").onclick = (e) =>
    open(
      all.find((s) => s.getBoundingClientRect().bottom > 100),
      e.currentTarget,
    );
  get("back").onclick = () => select(chosen - 1);
  get("next").onclick = () => select(chosen + 1);
  get("pin").onclick = () => {
    reference = reference === frames[chosen] ? null : frames[chosen];
    paint();
  };
  get("width").onclick = () => {
    slot = 1 - slot;
    reference = null;
    paint();
  };
  get("peek").onclick = () => {
    showing = !showing;
    pose();
  };
  get("scale").onclick = () => {
    full = !full;
    view.classList.toggle("full", full);
    get("scale").setAttribute("aria-pressed", String(full));
  };
  get("close").onclick = () => dialog.close();
  dialog.addEventListener("close", () => {
    ++revision;
    surface.replaceChildren();
    list.replaceChildren();
    origin?.focus({ preventScroll: true });
  });
  dialog.addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
      if (full && view === document.activeElement) return;
      e.preventDefault();
      select(chosen + (e.key === "ArrowRight" ? 1 : -1));
    }
    if (e.code === "Space" && !get("peek").disabled && e.target === view) {
      e.preventDefault();
      if (!e.repeat) get("peek").click();
    }
  });
})();
