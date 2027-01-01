(() => {
  "use strict";
  const board = document.querySelector(".inspection");
  const survey = document.querySelector("#survey");
  const overlay = document.querySelector("#overlay");
  const plane = overlay.querySelector(".plane");
  const input = document.querySelector("#divide");
  const pairs = board.querySelector("[name=mode]").closest("fieldset");
  const snapshots = [...survey.querySelectorAll(".candidate > div")];
  let previousPair = "";
  function place() {
    const value = input.valueAsNumber;
    plane.style.setProperty("--cut", value + "%");
    input.setAttribute(
      "aria-valuetext",
      previousPair[0] + " 占 " + value + "%，" + previousPair[1] + " 占 " + (100 - value) + "%",
    );
  }
  function choose() {
    const pair = pairs.querySelector(":checked").value;
    const side = pair === "side";
    survey.hidden = !side;
    overlay.hidden = side;
    if (side) return;
    previousPair = pair;
    ["left", "right"].forEach((position, i) => {
      const source = document.getElementById("picture-" + pair[i]);
      const layer = plane.querySelector(".image-" + position);
      overlay.querySelector("." + position + "-key").textContent = pair[i];
      layer.src = source.src;
      layer.alt = source.alt;
      if (!i) plane.style.setProperty("--original", source.getAttribute("width") + "px");
    });
    place();
  }
  input.addEventListener("input", place);
  pairs.addEventListener("change", choose);
  for (const [id, value] of [
    ["show-left", 100],
    ["reset", 50],
    ["show-right", 0],
  ]) {
    document.getElementById(id).addEventListener("click", () => {
      input.value = value;
      place();
    });
  }
  // Keep equal-size, original-scale stills on the same coordinates. No
  // proportional scroll mapping across screenshots of different dimensions.
  let driver = null;
  let frame = 0;
  for (const source of snapshots) {
    source.addEventListener(
      "scroll",
      () => {
        if (survey.hidden || !board.querySelector("#pixels").checked) return;
        if (driver && driver !== source) return;
        driver = source;
        cancelAnimationFrame(frame);
        frame = requestAnimationFrame(() => {
          driver = null;
        });
        const image = source.firstElementChild;
        for (const peer of snapshots) {
          const other = peer.firstElementChild;
          if (
            source === peer ||
            image.naturalWidth !== other.naturalWidth ||
            image.naturalHeight !== other.naturalHeight
          )
            continue;
          if (source.scrollTop !== peer.scrollTop) peer.scrollTop = source.scrollTop;
          if (source.scrollLeft !== peer.scrollLeft) peer.scrollLeft = source.scrollLeft;
        }
      },
      { passive: true },
    );
  }
  board.classList.add("ready");
  choose();
})();
