import { useEffect, useRef, useState } from 'react';
import { modelName } from './api.js';
import { taskSummary, formatNumber as n, formatMemory as memory, shortReport, exportName } from './reportSummary.js';

const metricNames = {
  total_seconds: ['Tổng thời gian', 's'], elapsed_seconds: ['Đã chạy', 's'], processing_fps: ['Tốc độ xử lý', 'FPS'],
  model_seconds: ['Thời gian model', 's'], mask_seconds: ['Tạo mask', 's'], model_load_seconds: ['Nạp model', 's'], frames: ['Frame đã xử lý', ''],
  ram_mb: ['RAM backend hiện tại', 'MiB'], child_ram_mb: ['RAM tiến trình con · gồm FFmpeg', 'MiB'],
  app_ram_mb: ['RAM backend + tiến trình con', 'MiB'], peak_app_ram_mb: ['RAM backend + con đỉnh', 'MiB'],
  peak_ram_mb: ['RAM backend đỉnh', 'MiB'],
  system_ram_percent: ['RAM toàn máy đang dùng', '%'], system_ram_available_mb: ['RAM toàn máy khả dụng', 'MiB'],
  gpu_device_mb: ['VRAM toàn GPU 0 hiện tại', 'MiB'], peak_gpu_device_mb: ['VRAM toàn GPU 0 đỉnh', 'MiB'],
  gpu_total_mb: ['Dung lượng VRAM GPU 0', 'MiB'], gpu_utilization_percent: ['GPU đang sử dụng', '%'],
  torch_allocated_mb: ['VRAM tensor PyTorch hiện tại', 'MiB'], torch_reserved_mb: ['VRAM PyTorch giữ · gồm tensor', 'MiB'],
  peak_torch_allocated_mb: ['VRAM tensor PyTorch đỉnh', 'MiB'], peak_torch_reserved_mb: ['VRAM PyTorch giữ đỉnh', 'MiB'],
  mean_cpu_percent: ['CPU backend trung bình', '%'], eta_seconds: ['Ước tính còn lại', 's'], tiles_per_frame: ['Vùng mỗi frame', ''],
  output_fps: ['FPS đầu ra', ''], reference_mean: ['Tham chiếu thực tế TB', 'frame'],
  reference_max: ['Tham chiếu thực tế tối đa', 'frame'], context_frames_max: ['Tổng frame/window tối đa', ''], scene_cuts: ['Chuyển cảnh trong nhóm', ''],
};

export function Metrics({ job }) {
  if (!job) return null;
  const summary = taskSummary(job);
  const live = !['done', 'error', 'cancelled'].includes(job.status);
  const cards = [
    ['Thời gian tổng', `${n(summary.seconds)} s`, live ? 'Đang chạy' : 'Gồm nạp model và xuất video'],
    ['Frame đã xử lý', `${n(summary.frames, 0)}${live && summary.total_frames ? ' / '+n(summary.total_frames, 0) : ''}`, 'Số frame đầu ra đã xử lý'],
    ['FPS xử lý', n(summary.fps), 'Frame / toàn bộ thời gian task'],
    [`RAM đỉnh · ${summary.ram_scope === 'app' ? 'app + FFmpeg' : 'backend'}`, memory(summary.ram_peak_mib), live ? `Hiện tại: ${memory(summary.ram_current_mib)}` : 'Bộ nhớ RAM cao nhất đã ghi'],
    ['GPU · trung bình / đỉnh', `${n(summary.gpu_mean_percent)}% / ${n(summary.gpu_peak_percent)}%`, summary.gpu_mean_percent == null ? 'Lượt này chưa ghi TB / đỉnh' : live ? `Hiện tại: ${n(summary.gpu_current_percent)}%` : 'Mức sử dụng toàn GPU'],
    ['VRAM đỉnh · toàn GPU', memory(summary.vram_peak_mib), live ? `Hiện tại: ${memory(summary.vram_current_mib)}` : 'Bộ nhớ GPU cao nhất đã ghi'],
  ];
  return <div id="metrics">
    <div id="reportSummary" className="metrics">{cards.map(([title, value, caption]) => <div className="metric" key={title}><span>{title}</span><strong>{value}</strong><small>{caption}</small></div>)}</div>
    <p className="hint">RAM/VRAM là đỉnh lấy mẫu. GPU/VRAM toàn thiết bị có thể gồm ứng dụng khác.</p>
    <details id="reportDetails"><summary>Chi tiết kỹ thuật</summary><p className="hint">{modelName(job.settings?.model || job.model)} · {job.runtime?.precision || '—'} · {job.providers?.includes('CUDAExecutionProvider') ? 'CUDA' : 'CPU'}</p><div className="metrics">
    {Object.entries(metricNames).filter(([key]) => job?.metrics?.[key] != null).map(([key, [name, unit]]) =>
      <div className="metric" key={key}><span>{name}</span><strong>{Number(job.metrics[key]).toLocaleString('vi-VN', { maximumFractionDigits: 2 })} {unit}</strong></div>)}
    </div>{job.urls?.['report.json'] && <a className="download" href={job.urls['report.json']} download={`${exportName(job)}_details.json`}>Tải JSON kỹ thuật</a>}</details>
  </div>;
}

export function ImageComparison({ entry, zoom }) {
  const beforeRef = useRef(null), afterRef = useRef(null);
  useEffect(() => {
    if (!entry) return;
    let disposed = false;
    const images = [];
    for (const [ref, name] of [[beforeRef, 'before.png'], [afterRef, 'after.png']]) {
      const image = new Image(); images.push(image);
      image.onload = () => {
        if (disposed || !ref.current) return;
        const [x, y, w, h] = zoom ? entry.settings.roi : [0, 0, 1, 1];
        const canvas = ref.current;
        canvas.width = Math.max(1, Math.round(w * image.width)); canvas.height = Math.max(1, Math.round(h * image.height));
        canvas.getContext('2d').drawImage(image, x * image.width, y * image.height, w * image.width, h * image.height, 0, 0, canvas.width, canvas.height);
      };
      image.src = entry.urls[name];
    }
    return () => { disposed = true; images.forEach(image => { image.onload = null; }); };
  }, [entry, zoom]);
  return <div className="compare"><figure><figcaption>TRƯỚC</figcaption><canvas id="beforeCanvas" ref={beforeRef} /></figure>
    <figure><figcaption id="afterLabel">SAU · {modelName(entry?.settings.model)}</figcaption><canvas id="afterCanvas" ref={afterRef} /></figure></div>;
}

export function RunHistory({ entries, onError, onRefresh, onSelect, busy }) {
  const [selection, setSelection] = useState({ a: '', b: '' });
  const aRef = useRef(null), bRef = useRef(null);
  useEffect(() => {
    if (entries.length) setSelection({ a: entries[Math.min(1, entries.length - 1)].id, b: entries[0].id });
  }, [entries]);
  const a = entries.find(entry => entry.id === selection.a), b = entries.find(entry => entry.id === selection.b);
  const label = entry => `${modelName(entry.settings.model)}${entry.settings.model==='sttn_yao' ? ` · ${(entry.runtime?.precision || entry.settings.yao_precision || 'fp16').toUpperCase()}` : ''}${entry.settings.model !== 'migan' ? ` · ref ${entry.settings.reference_count<0?'tất cả':'≤'+entry.settings.reference_count}/cách ${entry.settings.reference_stride}` : ''} · ${entry.settings.start}s/${entry.metrics.duration_seconds}s`;
  const signature = entry => JSON.stringify([entry.source?.path || entry.settings.video_id, entry.settings.start, entry.metrics.duration_seconds, entry.metrics.output_fps, entry.settings.roi, entry.settings.context_padding]);
  return <section id="historyPanel"><div className="section-head"><h2>Lịch sử video đã lưu</h2><button id="refreshHistory" onClick={onRefresh}>Tải lại lịch sử</button></div>
    <p className="hint">{entries.length} kết quả. Video và thông số lưu tại thư mục data trên máy backend, vẫn còn khi đóng trình duyệt hoặc khởi động lại app. Chọn A/B bên dưới để so sánh.</p>
    <div id="runHistory">{entries.map(entry => <div className="run-summary" key={entry.id}>
      <strong>{entry.source?.name || entry.id.slice(0,8)}</strong>{entry.saved_at ? ` · ${new Date(entry.saved_at*1000).toLocaleString('vi-VN')}` : ''}<br />
      <div>{label(entry)}</div><div className="history-metrics">{shortReport(entry)}</div>
      <div className="row"><button disabled={busy} onClick={()=>onSelect(entry)}>Xem kết quả / báo cáo</button><a className="download" href={entry.urls['result.mp4']} download={`${exportName(entry)}.mp4`}>Tải video</a><a className="download" href={entry.urls['report.txt'] || `/api/jobs/${entry.id}/report.txt`} download={`${exportName(entry)}.txt`}>Tải báo cáo</a></div>
      {entry.output_path && <details><summary>Đường dẫn lưu</summary><div className="hint">{entry.output_path}</div></details>}
    </div>)}</div>
    <div className="grid">{[['a', 'A'], ['b', 'B']].map(([key, name]) => <label key={key}>Kết quả {name}<select id={`compare${name}`} value={selection[key]} onChange={event => setSelection(old => ({ ...old, [key]: event.target.value }))}>{entries.map(entry => <option key={entry.id} value={entry.id}>{label(entry)}</option>)}</select></label>)}</div>
    <p id="comparisonNote" className="hint">{a && b ? signature(a) === signature(b) ? 'Hai lượt cùng video, đoạn, FPS, ROI và vùng ảnh quanh ROI.' : 'Hai lượt có thông số đầu vào khác nhau; hãy đối chiếu report.json trước khi kết luận.' : ''}</p>
    <div className="compare"><figure><figcaption id="runALabel">{a ? `${modelName(a.settings.model)} · ${n(taskSummary(a).fps)} FPS xử lý` : 'A'}</figcaption>
      <video id="runA" ref={aRef} src={a?.urls['result.mp4']} controls playsInline preload="metadata"
        onPause={() => bRef.current?.pause()} onTimeUpdate={() => { if (aRef.current && bRef.current && !aRef.current.paused && Math.abs(aRef.current.currentTime - bRef.current.currentTime) > .15) bRef.current.currentTime = aRef.current.currentTime; }} /></figure>
      <figure><figcaption id="runBLabel">{b ? `${modelName(b.settings.model)} · ${n(taskSummary(b).fps)} FPS xử lý` : 'B'}</figcaption><video id="runB" ref={bRef} src={b?.urls['result.mp4']} controls playsInline muted preload="metadata" /></figure></div>
    <div className="row"><button id="playComparison" disabled={!a || !b} onClick={async () => { aRef.current.currentTime = 0; bRef.current.currentTime = 0; try { await Promise.all([aRef.current.play(), bRef.current.play()]); } catch (error) { onError(error.message); } }}>Phát cả hai từ đầu</button>
      <button id="pauseComparison" onClick={() => { aRef.current?.pause(); bRef.current?.pause(); }}>Dừng cả hai</button></div>
  </section>;
}
