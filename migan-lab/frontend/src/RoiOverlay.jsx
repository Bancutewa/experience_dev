import { useCallback, useEffect, useLayoutEffect, useRef } from 'react';
import { clamp, contextRect, dragRect, handles, hitTest, paddingFromRect, quantizeROI } from './geometry.js';

export default function RoiOverlay(props) {
  const canvasRef = useRef(null), dragRef = useRef(null), latest = useRef(props);
  latest.current = props;

  const draw = useCallback(() => {
    const { videoRef, video, roi, padding, editMode, showContext } = latest.current;
    const source = videoRef.current, canvas = canvasRef.current;
    if (!source || !canvas) return;
    const box = source.getBoundingClientRect();
    const scale = source.videoWidth ? Math.min(box.width / source.videoWidth, box.height / source.videoHeight) : 1;
    const cw = Math.max(1, source.videoWidth ? source.videoWidth * scale : box.width);
    const ch = Math.max(1, source.videoHeight ? source.videoHeight * scale : box.height);
    canvas.style.width = `${cw}px`; canvas.style.height = `${ch}px`;
    canvas.style.left = `${(box.width - cw) / 2}px`; canvas.style.top = `${(box.height - ch) / 2}px`;
    canvas.width = Math.round(cw * devicePixelRatio); canvas.height = Math.round(ch * devicePixelRatio);
    const ctx = canvas.getContext('2d'); ctx.scale(devicePixelRatio, devicePixelRatio);
    if (!video) return;
    const rects = { roi, context: contextRect(roi, padding, video) };
    for (const name of editMode === 'roi' ? ['context', 'roi'] : ['roi', 'context']) {
      if (name === 'context' && !showContext) continue;
      const [x, y, w, h] = rects[name], active = name === editMode;
      const color = name === 'roi' ? '#ff6475' : '#67dfbb';
      ctx.fillStyle = name === 'roi' ? '#ff425a33' : '#67dfbb0a'; ctx.fillRect(x * cw, y * ch, w * cw, h * ch);
      ctx.strokeStyle = color; ctx.lineWidth = active ? 2.5 : 1.5;
      ctx.setLineDash(name === 'context' ? [7, 5] : []); ctx.strokeRect(x * cw, y * ch, w * cw, h * ch); ctx.setLineDash([]);
      if (!active) continue;
      ctx.font = '12px system-ui';
      const label = name === 'roi' ? 'VÙNG XOÁ' : 'ẢNH QUANH ROI';
      const labelWidth = ctx.measureText(label).width + 14;
      const lx = clamp(x * cw, 0, Math.max(0, cw - labelWidth));
      const ly = y * ch >= 25 ? y * ch - 25 : Math.min(ch - 24, (y + h) * ch + 5);
      ctx.fillStyle = '#0b1018e8'; ctx.fillRect(lx, ly, labelWidth, 21);
      ctx.fillStyle = color; ctx.fillText(label, lx + 7, ly + 15);
      for (const [, hx, hy] of handles(rects[name])) {
        const px = clamp(hx * cw, 6, cw - 6), py = clamp(hy * ch, 6, ch - 6);
        ctx.fillStyle = '#0b1018'; ctx.fillRect(px - 5, py - 5, 10, 10);
        ctx.strokeStyle = color; ctx.lineWidth = 2; ctx.strokeRect(px - 5, py - 5, 10, 10);
      }
    }
  }, []);

  useEffect(() => {
    const source = latest.current.videoRef.current;
    const observer = new ResizeObserver(draw);
    observer.observe(source); source.addEventListener('loadedmetadata', draw);
    return () => { observer.disconnect(); source.removeEventListener('loadedmetadata', draw); };
  }, [draw]);
  useLayoutEffect(draw, [draw, props.video, props.roi, props.padding, props.editMode, props.showContext]);

  function point(event) {
    const box = canvasRef.current.getBoundingClientRect();
    return [clamp((event.clientX - box.left) / box.width, 0, 1), clamp((event.clientY - box.top) / box.height, 0, 1)];
  }
  function finish(cancel = false) {
    const drag = dragRef.current;
    if (!drag) return;
    const box = canvasRef.current.getBoundingClientRect(), p = latest.current;
    if (cancel || (drag.action === 'draw' && Math.hypot((drag.last[0] - drag.start[0]) * box.width, (drag.last[1] - drag.start[1]) * box.height) < 3)) {
      p.onROIChange(drag.originalROI); p.onPaddingChange(drag.originalPadding);
    }
    dragRef.current = null;
    if (canvasRef.current.hasPointerCapture(drag.pointerId)) canvasRef.current.releasePointerCapture(drag.pointerId);
    p.onRedrawChange(false);
  }
  function pointerDown(event) {
    const p = latest.current, canvas = canvasRef.current;
    if (!p.video || p.busy || event.button !== 0) return;
    event.preventDefault(); p.videoRef.current.pause(); canvas.focus({ preventScroll: true });
    const at = point(event), box = canvas.getBoundingClientRect();
    let mode = p.editMode;
    let action = p.redraw ? 'draw' : hitTest(at, mode === 'roi' ? p.roi : contextRect(p.roi, p.padding, p.video), box, event.pointerType === 'touch');
    if (!action && !p.redraw && p.showContext) {
      const other = mode === 'roi' ? 'context' : 'roi';
      const hit = hitTest(at, other === 'roi' ? p.roi : contextRect(p.roi, p.padding, p.video), box, event.pointerType === 'touch');
      if (hit && hit !== 'move') { mode = other; p.onModeChange(other); action = hit; }
    }
    dragRef.current = { start: at, last: at, rect: [...(mode === 'roi' ? p.roi : contextRect(p.roi, p.padding, p.video))],
      mode, action: action || 'draw', originalROI: [...p.roi], originalPadding: [...p.padding], pointerId: event.pointerId };
    canvas.setPointerCapture(event.pointerId);
  }
  function pointerMove(event) {
    const p = latest.current, canvas = canvasRef.current, drag = dragRef.current;
    if (!p.video) return;
    const at = point(event);
    if (!drag) {
      const hit = hitTest(at, p.editMode === 'roi' ? p.roi : contextRect(p.roi, p.padding, p.video), canvas.getBoundingClientRect(), event.pointerType === 'touch');
      const cursors = { nw: 'nwse-resize', se: 'nwse-resize', ne: 'nesw-resize', sw: 'nesw-resize', n: 'ns-resize', s: 'ns-resize', w: 'ew-resize', e: 'ew-resize', move: 'move' };
      canvas.style.cursor = p.busy ? 'wait' : p.redraw ? 'crosshair' : cursors[hit] || 'crosshair';
      return;
    }
    if (event.pointerId !== drag.pointerId) return;
    drag.last = at;
    const rect = dragRect(drag, at, p.video);
    if (drag.mode === 'roi') p.onROIChange(quantizeROI(rect, p.video));
    else p.onPaddingChange(paddingFromRect(rect, drag.originalROI, p.video));
  }
  return <canvas id="overlay" ref={canvasRef} tabIndex={0}
    aria-label="Kéo di chuyển hoặc thay đổi kích thước khung đã chọn. Escape để huỷ thao tác."
    onPointerDown={pointerDown} onPointerMove={pointerMove} onPointerUp={() => finish()}
    onPointerCancel={() => finish(true)} onLostPointerCapture={() => finish(true)}
    onKeyDown={event => { if (event.key === 'Escape') { event.preventDefault(); if (dragRef.current) finish(true); else props.onRedrawChange(false); } }} />;
}
