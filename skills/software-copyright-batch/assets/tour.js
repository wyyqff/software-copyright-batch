(() => {
  "use strict";
  // A bookmark records the public lesson and target, never a local path or a prompt.
  const goals = [...document.querySelectorAll('.chapters input[name="scope"]')];
  const modes = [...document.querySelectorAll(".chapter-title input")];
  const slug = (el) => el.id.slice("scope-".length);
  function recall() {
    const [key, platform] = (location.hash.slice(1) || "new/windows").split("/");
    const goal = goals.find((el) => slug(el) === key);
    if (!goal) return;
    goal.checked = true;
    const mode = modes.find(
      (el) => el.name === key + "-platform" && el.value === (platform || "windows"),
    );
    if (mode) mode.checked = true;
  }
  function bookmark() {
    const key = slug(goals.find((el) => el.checked));
    const mode = modes.find((el) => el.name === key + "-platform" && el.checked);
    location.hash = key + (mode ? "/" + mode.value : "");
  }
  for (const input of [...goals, ...modes]) input.addEventListener("change", bookmark);
  window.addEventListener("hashchange", recall);
  recall();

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
