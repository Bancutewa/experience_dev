export const clamp = (value, lo, hi) => Math.max(lo, Math.min(hi, value));

export function contextRect(roi, padding, video) {
  const [x, y, w, h] = roi;
  const [l, t, r, b] = padding;
  const left = Math.max(0, x - l / video.width), top = Math.max(0, y - t / video.height);
  const right = Math.min(1, x + w + r / video.width), bottom = Math.min(1, y + h + b / video.height);
  return [left, top, right - left, bottom - top];
}

export function paddingFromRect(rect, roi, video) {
  const [x, y, w, h] = roi, [l, t, cw, ch] = rect;
  return [(x - l) * video.width, (y - t) * video.height, (l + cw - x - w) * video.width, (t + ch - y - h) * video.height]
    .map(value => clamp(Math.round(value), 0, 4096));
}

export function quantizeROI(rect, video) {
  const [x, y, w, h] = rect;
  const left = clamp(Math.round(x * video.width), 0, video.width - 1);
  const top = clamp(Math.round(y * video.height), 0, video.height - 1);
  const right = clamp(Math.round((x + w) * video.width), left + 1, video.width);
  const bottom = clamp(Math.round((y + h) * video.height), top + 1, video.height);
  return [left / video.width, top / video.height, (right - left) / video.width, (bottom - top) / video.height];
}

export function handles([x, y, w, h]) {
  return [['nw', x, y], ['n', x + w / 2, y], ['ne', x + w, y], ['e', x + w, y + h / 2],
    ['se', x + w, y + h], ['s', x + w / 2, y + h], ['sw', x, y + h], ['w', x, y + h / 2]];
}

export function hitTest(p, rect, box, touch = false) {
  const radius = touch ? 15 : 9;
  for (const [name, x, y] of handles(rect)) {
    if (Math.hypot(p[0] * box.width - clamp(x * box.width, 6, box.width - 6), p[1] * box.height - clamp(y * box.height, 6, box.height - 6)) <= radius) return name;
  }
  const [x, y, w, h] = rect, dx = radius / box.width, dy = radius / box.height;
  if (p[0] >= x - dx && p[0] <= x + w + dx && p[1] >= y - dy && p[1] <= y + h + dy) {
    if (Math.abs(p[0] - x) <= dx) return 'w';
    if (Math.abs(p[0] - x - w) <= dx) return 'e';
    if (Math.abs(p[1] - y) <= dy) return 'n';
    if (Math.abs(p[1] - y - h) <= dy) return 's';
    return 'move';
  }
  return null;
}

export function dragRect(drag, p, video) {
  const [x, y, w, h] = drag.rect, dx = p[0] - drag.start[0], dy = p[1] - drag.start[1];
  const [rx, ry, rw, rh] = drag.originalROI;
  let l = x, t = y, r = x + w, b = y + h;
  if (drag.action === 'draw') {
    l = Math.min(drag.start[0], p[0]); r = Math.max(drag.start[0], p[0]);
    t = Math.min(drag.start[1], p[1]); b = Math.max(drag.start[1], p[1]);
    if (drag.mode === 'context') { l = Math.min(l, rx); t = Math.min(t, ry); r = Math.max(r, rx + rw); b = Math.max(b, ry + rh); }
  } else if (drag.action === 'move') {
    if (drag.mode === 'context') {
      l = clamp(x + dx, Math.max(0, rx + rw - w), Math.min(rx, 1 - w));
      t = clamp(y + dy, Math.max(0, ry + rh - h), Math.min(ry, 1 - h));
    } else { l = clamp(x + dx, 0, 1 - w); t = clamp(y + dy, 0, 1 - h); }
    r = l + w; b = t + h;
  } else {
    if (drag.action.includes('w')) l = clamp(x + dx, 0, drag.mode === 'context' ? rx : r - 1 / video.width);
    if (drag.action.includes('e')) r = clamp(x + w + dx, drag.mode === 'context' ? rx + rw : l + 1 / video.width, 1);
    if (drag.action.includes('n')) t = clamp(y + dy, 0, drag.mode === 'context' ? ry : b - 1 / video.height);
    if (drag.action.includes('s')) b = clamp(y + h + dy, drag.mode === 'context' ? ry + rh : t + 1 / video.height, 1);
  }
  return [l, t, r - l, b - t];
}
