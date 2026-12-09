function bindTechnologyHeatMap() {
  const map = document.querySelector(".technology-map");
  if (!map || map.dataset.bound) return;
  map.dataset.bound = "true";

  const titles = JSON.parse(map.dataset.titles);
  const status = map.querySelector(".heat-selection");
  const list = map.querySelector(".heat-talk-list");
  let selected = null;

  map.addEventListener("click", (event) => {
    const cell = event.target.closest("button[data-talks]");
    if (!cell) return;

    selected?.setAttribute("aria-pressed", "false");
    selected = cell;
    selected.setAttribute("aria-pressed", "true");
    status.textContent = cell.getAttribute("aria-label");
    const items = cell.dataset.talks.split(",").map((id) => {
      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = new URL(`../sessions/${encodeURIComponent(id)}/`, document.baseURI);
      link.textContent = titles[id];
      item.append(link);
      return item;
    });
    list.replaceChildren(...items);
  });
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", bindTechnologyHeatMap);
} else {
  bindTechnologyHeatMap();
}

if (typeof document$ !== "undefined") {
  document$.subscribe(bindTechnologyHeatMap);
}
