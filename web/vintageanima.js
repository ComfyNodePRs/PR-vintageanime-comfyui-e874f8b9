const { app } = window.comfyAPI.app;

const NODE = "VintageAnimaPrompt";
const SEPARATOR = " \u2014 ";
const CHARACTER_IDS = ["character", "character_2", "character_3"];

function findWidget(node, id) {
  return node.widgets?.find((widget) => widget.name === id);
}

function seriesOf(label) {
  const text = String(label ?? "");
  const index = text.lastIndexOf(SEPARATOR);
  return index < 0 ? "" : text.slice(index + SEPARATOR.length);
}

function fullList(widget) {
  if (!widget._vaAll) {
    const values = widget.options?.values;
    widget._vaAll = Array.isArray(values) ? values.slice() : [];
  }
  return widget._vaAll;
}

function applyCharacterFilter(node) {
  const series = findWidget(node, "series");
  const limit = findWidget(node, "limit_to_series");
  const title = series?.value;
  const limited = limit?.value !== false && title && title !== "none";

  for (const id of CHARACTER_IDS) {
    const widget = findWidget(node, id);
    if (!widget?.options) continue;
    const all = fullList(widget);
    const next = limited
      ? all.filter((value) => value === "none" || seriesOf(value) === title)
      : all.slice();
    widget.options.values = next;
    if (widget.value && !next.includes(widget.value)) widget.value = "none";
  }
}

function enlargeDescription(node) {
  const widget = findWidget(node, "body");
  if (!widget || widget._vaSized) return;
  widget._vaSized = true;
  widget.computeLayoutSize = () => ({
    minHeight: 176,
    maxHeight: 1000000,
    minWidth: 340,
  });
}

function watch(node, id) {
  const widget = findWidget(node, id);
  if (!widget || widget._vaWatch) return;
  widget._vaWatch = true;
  const previous = widget.callback;
  widget.callback = function () {
    const result = previous?.apply(this, arguments);
    applyCharacterFilter(node);
    return result;
  };
}

function prepare(node) {
  if (!node.widgets || node.widgets.length < 8) return false;
  enlargeDescription(node);
  watch(node, "series");
  watch(node, "limit_to_series");
  applyCharacterFilter(node);
  const size = node.computeSize();
  node.setSize([Math.max(size[0], 420), size[1]]);
  return true;
}

function prepareSoon(node) {
  if (prepare(node)) return;
  requestAnimationFrame(() => {
    if (!prepare(node)) setTimeout(() => prepare(node), 50);
  });
}

app.registerExtension({
  name: "VintageAnima.Prompt",
  async beforeRegisterNodeDef(nodeType, nodeData) {
    if (nodeData.name !== NODE) return;
    const onCreated = nodeType.prototype.onNodeCreated;
    nodeType.prototype.onNodeCreated = function () {
      const result = onCreated?.apply(this, arguments);
      prepareSoon(this);
      return result;
    };
    const onConfigure = nodeType.prototype.onConfigure;
    nodeType.prototype.onConfigure = function () {
      const result = onConfigure?.apply(this, arguments);
      prepareSoon(this);
      return result;
    };
  },
  nodeCreated(node) {
    if (node.comfyClass !== NODE) return;
    prepareSoon(node);
  },
});
