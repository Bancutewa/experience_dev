import { useEffect, useMemo, useRef, useState } from 'react';
import { api, post } from './api.js';
import { clamp, quantizeROI } from './geometry.js';
import RoiOverlay from './RoiOverlay.jsx';
import { ImageComparison, Metrics, RunHistory } from './Results.jsx';
import { exportName } from './reportSummary.js';

const defaults = {
  model: 'migan', contextLeft: 64, contextTop: 96, contextRight: 64, contextBottom: 96,
  tileWidth: 512, overlap: 64, feather: 0, start: 0, duration: 15, fps: 0,
  refCount: 2, refStride: 10, neighborRadius: 5, batchFrames: 50, sceneThreshold: 25,
  device: 'auto', crf: 18, preset: 'fast',
  yaoPrecision: 'fp16', yaoContext: 'auto', maskMode: 'ocr_color', maskColor: 'white_cyan', maskDilation: 3, maskBrightness: 190, maskLegacyFilter: false,
};
const initialROI = [.05, .80, .90, .10];
const roiFields = ['rx', 'ry', 'rw', 'rh'];
const roiPixels = (roi, video) => roi.map((value, i) => Math.round(value * (i % 2 ? video.height : video.width)));

function NumberField({ id, label, value, onChange, min = 0, max, step = 1, disabled = false }) {
  return <label>{label}<input id={id} type="number" value={value} onChange={event => onChange(id, event.target.value)} min={min} max={max} step={step} required disabled={disabled} /></label>;
}

export default function App() {
  const [path, setPath] = useState('');
  const [video, setVideo] = useState(null);
  const [params, setParams] = useState(defaults);
  const [roi, setROI] = useState(initialROI);
  const [roiText, setROIText] = useState([0, 0, 1, 1]);
  const [editMode, setEditMode] = useState('roi');
  const [redraw, setRedraw] = useState(false);
  const [showContext, setShowContext] = useState(true);
  const [currentTime, setCurrentTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [browserNote, setBrowserNote] = useState('Nên dùng MP4 H.264 để xem trực tiếp trên trình duyệt. Backend có thể đọc thêm các định dạng khác.');
  const [loadingVideo, setLoadingVideo] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [activeJobId, setActiveJobId] = useState(null);
  const [job, setJob] = useState(null);
  const [notice, setNotice] = useState({ text: 'Model được giữ trong bộ nhớ giữa các lần chạy cùng thiết bị.', error: false });
  const [health, setHealth] = useState(null);
  const [lastResult, setLastResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [zoom, setZoom] = useState(false);
  const videoRef = useRef(null), resultRef = useRef(null), formRef = useRef(null);
  const busy = loadingVideo || submitting || activeJobId !== null;
  const temporal = params.model !== 'migan';
  const masked = params.model === 'sttn_det';
  const yao = params.model === 'sttn_yao';
  const onnxFP16 = params.model === 'sttn_onnx_fp16';
  const contextLocked = masked || (yao && params.yaoContext === 'auto');
  const padding = useMemo(() => ['contextLeft', 'contextTop', 'contextRight', 'contextBottom'].map(id => clamp(Number(params[id]) || 0, 0, 4096)), [params.contextLeft, params.contextTop, params.contextRight, params.contextBottom]);
  const processingFPS = Number(params.fps) || video?.fps || 30;
  const change = (id, value) => setParams(old => ({ ...old, [id]: value }));
  const message = (text, error = false) => setNotice({ text, error });
  async function refreshHistory() {
    try { setHistory(await api('/api/history')); }
    catch(error) { message(`Không tải được lịch sử: ${error.message}`, true); }
  }
  const numberField = (id, label, extra = {}) => <NumberField id={id} label={label} value={params[id]} onChange={change} {...extra} />;

  useEffect(() => {
    const controller = new AbortController();
    api('/api/health', { signal: controller.signal }).then(setHealth).catch(error => { if (error.name !== 'AbortError') message(`Backend chưa sẵn sàng: ${error.message}`, true); });
    api('/api/history', { signal: controller.signal }).then(entries => {
      setHistory(old => [...old, ...entries.filter(entry => !old.some(item => item.id === entry.id))]);
      if(entries.length) { setLastResult(old => old || entries[0]); setJob(old => old || entries[0]); }
    }).catch(error => { if (error.name !== 'AbortError') message(`Không tải được lịch sử: ${error.message}`, true); });
    return () => controller.abort();
  }, []);

  // Fast Refresh resumes polling the same job, without submitting a duplicate.
  useEffect(() => {
    if (!activeJobId) return;
    const controller = new AbortController();
    let disposed = false, timer;
    async function poll() {
      try {
        const update = await api(`/api/jobs/${activeJobId}`, { signal: controller.signal });
        if (disposed) return;
        setJob(update);
        if (update.status === 'done') {
          setLastResult(update);
          if (update.urls['result.mp4']) setHistory(old => [update, ...old.filter(entry => entry.id !== update.id)]);
          setActiveJobId(null);
          message('Hoàn tất. VRAM đo toàn GPU 0 (có thể gồm ứng dụng khác). Xem report.json để đọc đầy đủ thông số.');
        } else if (update.status === 'error' || update.status === 'cancelled') {
          setActiveJobId(null); message(update.error || 'Đã huỷ job.', update.status === 'error');
        } else timer = setTimeout(poll, 800);
      } catch (error) {
        if (!disposed && error.name !== 'AbortError') { setActiveJobId(null); setJob(old => ({ ...old, stage: 'Có lỗi' })); message(error.message, true); }
      }
    }
    poll();
    return () => { disposed = true; clearTimeout(timer); controller.abort(); };
  }, [activeJobId]);

  function updateROI(next) { setROI(next); if (video) setROIText(roiPixels(next, video)); }
  function changeROI(index, value) {
    setROIText(old => old.map((item, i) => i === index ? value : item));
    if (!video || value === '' || !Number.isFinite(Number(value))) return;
    const values = roiPixels(roi, video); values[index] = Number(value);
    const x = clamp(values[0], 0, video.width - 1), y = clamp(values[1], 0, video.height - 1);
    const w = clamp(values[2], 1, video.width - x), h = clamp(values[3], 1, video.height - y);
    setROI(quantizeROI([x / video.width, y / video.height, w / video.width, h / video.height], video));
  }
  function updatePadding(values) { setParams(old => ({ ...old, contextLeft: values[0], contextTop: values[1], contextRight: values[2], contextBottom: values[3] })); }
  function chooseMode(mode) { setEditMode(mode); setRedraw(false); if (mode === 'context') setShowContext(true); }
  function changeModel(next) {
    setParams(old => ({ ...old, model: next, ...(next === 'sttn_onnx_fp16' && old.device === 'cpu' ? { device: 'auto' } : {}), ...(next === 'sttn_det' || next === 'sttn_yao' ? { refCount: -1, refStride: 10, neighborRadius: 5, batchFrames: 50, crf: next==='sttn_det'?17:18, yaoPrecision:'fp16', yaoContext:'auto' } : Number(old.refCount)<0 ? { refCount: 2 } : {}) }));
    if(next==='sttn_det'||next==='sttn_yao')chooseMode('roi');
  }
  function yaoPreset(){
    if(!video||video.width!==1280||video.height!==720)return message('Preset video cổ trang cần video 1280 × 720. Video khác vẫn dùng AUTO Yao và chọn ROI riêng.',true);
    updateROI([40/1280,592/720,1200/1280,62/720]);chooseMode('roi');
    setParams(old=>({...old,model:'sttn_yao',start:0,duration:15,fps:30,contextLeft:40,contextTop:112,contextRight:40,contextBottom:66,
      refCount:-1,refStride:10,neighborRadius:5,batchFrames:50,sceneThreshold:25,yaoPrecision:'fp16',yaoContext:'manual',feather:0,crf:18,preset:'fast'}));
    message('Đã nạp pipeline cổ trang cũ: ROI40/592/1200/62, crop0/480/1280/240, FP16, ±5/cách10, batch50 và tách cảnh. Đổi độ dài thành 0 để chạy hết video.');
  }
  function legacyPreset(){
    if(!video||video.width!==852||video.height!==480)return message('Preset này dành cho source.mp4 852 × 480. Video khác vẫn chọn ROI và chạy STTN_DET bình thường.',true);
    updateROI([0,375/480,1,70/480]);chooseMode('roi');
    setParams(old=>({...old,model:'sttn_det',start:0,duration:15,fps:30,contextLeft:0,contextRight:0,contextTop:135,contextBottom:35,
      refCount:-1,refStride:10,neighborRadius:5,batchFrames:50,maskMode:'ocr_color',maskColor:'white_cyan',maskDilation:3,maskBrightness:190,maskLegacyFilter:true,feather:0,crf:17,preset:'fast'}));
    message('Đã nạp ROI/mask và tham số 5/10/FP32 của video cũ. Phần chia dải và ghép nay theo mã Yao STTN_DET.');
  }
  function attachVideo(data) {
    setVideo(data); setROI(initialROI); setROIText(roiPixels(initialROI, data)); change('start', 0); setCurrentTime(0); setPlaying(false); setRedraw(false);
    setBrowserNote('Nên dùng MP4 H.264 để xem trực tiếp trên trình duyệt. Backend có thể đọc thêm các định dạng khác.');
    message('Đã mở video. Chọn khung đỏ/xanh, kéo cạnh hoặc góc để chỉnh rồi Preview 1 frame.');
  }
  async function openLocal() {
    if (busy) return; setLoadingVideo(true);
    try { attachVideo(await post('/api/videos/local', { path })); } catch (error) { message(error.message, true); } finally { setLoadingVideo(false); }
  }
  async function upload(event) {
    const file = event.target.files[0]; event.target.value = '';
    if (!file || busy) return;
    setLoadingVideo(true); message('Đang tải video vào thư mục data…');
    const body = new FormData(); body.append('file', file);
    try { attachVideo(await api('/api/videos/upload', { method: 'POST', body })); } catch (error) { message(error.message, true); } finally { setLoadingVideo(false); }
  }
  function payload(mode) {
    const n = key => Number(params[key]);
    return { video_id: video.id, model: params.model, mode, roi: [...roi], start: n('start'), duration: n('duration'), fps: n('fps'),
      context_padding: padding, context_x: Math.max(padding[0], padding[2]), context_y: Math.max(padding[1], padding[3]),
      tile_width: n('tileWidth'), tile_overlap: n('overlap'), feather: n('feather'), reference_count: n('refCount'), reference_stride: n('refStride'),
      neighbor_radius: n('neighborRadius'), batch_frames: n('batchFrames'), scene_threshold: n('sceneThreshold'), device: params.device, crf: n('crf'), preset: params.preset,
      yao_precision:params.yaoPrecision,yao_context_mode:params.yaoContext,mask_mode:params.maskMode,mask_color:params.maskColor,mask_dilation:n('maskDilation'),mask_brightness:n('maskBrightness'),mask_legacy_filter:params.maskLegacyFilter };
  }
  async function run(mode) {
    if (busy) return;
    if (!video) return message('Hãy mở video trước.', true);
    if (!formRef.current.reportValidity()) return;
    videoRef.current.pause(); resultRef.current?.pause(); setSubmitting(true); setJob({ stage: 'Đang gửi job', progress: 0, metrics: {} });
    try {
      const created = await post('/api/jobs', payload(mode)); setJob(created); setActiveJobId(created.id); message('Job đang chạy. Lần đầu nạp model/CUDA có thể lâu hơn.');
    } catch (error) { message(error.message, true); setJob({ stage: 'Có lỗi', progress: 0 }); } finally { setSubmitting(false); }
  }
  async function cancel() {
    if (!activeJobId) return;
    try { await post(`/api/jobs/${activeJobId}/cancel`, {}); message('Đang huỷ sau lượt inference hiện tại…'); } catch (error) { message(error.message, true); }
  }
  async function syncOriginalResult() {
    if (!lastResult?.urls['result.mp4'] || !video) return;
    videoRef.current.currentTime = lastResult.settings.start + resultRef.current.currentTime; videoRef.current.muted = true;
    try { await Promise.all([videoRef.current.play(), resultRef.current.play()]); } catch (error) { message(error.message, true); }
  }

  return <>
    <header><div><span className="badge">LOCAL EXPERIMENT</span><h1>Inpainting <em>Lab</em></h1></div><span id="health" className="muted">{health ? `${health.providers.includes('CUDAExecutionProvider') ? 'CUDA có sẵn' : 'CPU'} · MI-GAN ${health.model_cached ? '✓' : 'chưa tải'} · STTN ${health.sttn_cached ? '✓' : 'chưa tải'}` : 'Đang kiểm tra backend…'}</span></header>
    <main><aside>
      <section><h2>01 <span>Video đầu vào</span></h2><label>Đường dẫn trên máy backend<input id="path" value={path} onChange={event => setPath(event.target.value)} disabled={busy} placeholder={'C:\\Users\\trann\\Videos\\source (2).mp4'} /></label>
        <div className="row"><button id="open" onClick={openLocal} disabled={busy}>Mở đường dẫn</button><label className="file-button">Chọn file<input id="file" type="file" accept="video/*" hidden onChange={upload} disabled={busy} /></label></div>
        <p id="meta" className="hint">{video ? `${video.name} · ${video.width} × ${video.height} · ${video.fps.toFixed(3)} FPS · ${video.duration.toFixed(2)} giây` : 'Mở file rồi kéo chuột trên ảnh để chọn vùng xoá.'}</p></section>
      <form id="settings" ref={formRef} onSubmit={event => { event.preventDefault(); run('clip'); }}>
        <section><h2>Model xử lý</h2><label>Chọn model<select id="model" value={params.model} onChange={event => changeModel(event.target.value)}><option value="migan">MI-GAN · từng ảnh</option><option value="sttn_onnx">STTN_AUTO ONNX · VideoWipe · FP32</option><option value="sttn_onnx_fp16">STTN_AUTO ONNX · VideoWipe · FP16</option><option value="sttn_vw_torch">STTN_AUTO · VideoWipe · TorchBackend</option><option value="sttn_yao">STTN_AUTO · Yao · PyTorch FP16</option><option value="sttn_det">STTN_DET · Yao · mask nét chữ</option></select></label><p id="modelHint" className="hint">{onnxFP16 ? 'VideoWipe ONNX FP16: cùng pipeline FP32, cần CUDA; graph chuyển đổi local, một số toán tử giữ FP32 để tương thích.' : yao ? 'STTN_AUTO Yao: ảnh nguyên chữ, không OCR/mask nét chữ; trộn 50/50, tự tách cảnh trước khi chia batch.' : masked ? 'STTN_DET theo mã Yao: PyTorch FP32, ảnh và mask, ghép theo nét chữ.' : temporal ? 'STTN_AUTO ONNX của VideoWipe: dùng nhiều frame để tái tạo crop 640 × 120, chỉ ghép vào ROI đỏ.' : 'MI-GAN nhìn ảnh hiện tại, dùng tile 512 × 512.'}</p></section>
        {yao && <section><h2>STTN_AUTO · Yao · PyTorch</h2>
          <label>Độ chính xác<select id="yaoPrecision" value={params.yaoPrecision} onChange={e=>change('yaoPrecision',e.target.value)}><option value="fp16">FP16 · CUDA · lần test cổ trang cũ</option><option value="fp32">FP32</option></select></label>
          <label>Vùng ảnh xử lý<select id="yaoContext" value={params.yaoContext} onChange={e=>{change('yaoContext',e.target.value);chooseMode('roi');}}><option value="auto">Tự tính dải full-width theo ROI · như Yao</option><option value="manual">Dùng khung ảnh quanh ROI kéo thả</option></select></label>
          <button id="yaoPreset" type="button" onClick={yaoPreset}>Nạp preset cổ trang · source (2)</button>
          <p className="hint">Preset dành cho 1280 × 720: crop Y480–720, ROI X40/Y592/W1200/H62, FP16, lân cận ±5, mọi tham chiếu cách10, nhóm50, ngưỡng cảnh25, CRF18. CPU dùng FP32; report ghi độ chính xác thực tế.</p>
        </section>}
        {masked && <section><h2>Mask nét chữ · STTN_DET</h2>
          <label>Cách tạo mask<select id="maskMode" value={params.maskMode} onChange={e=>change('maskMode',e.target.value)}><option value="ocr_color">OCR lọc vùng chữ + lọc màu nét</option><option value="color">Chỉ lọc màu trong ROI · không OCR</option></select></label>
          <label>Màu chữ<select id="maskColor" value={params.maskColor} onChange={e=>change('maskColor',e.target.value)}><option value="white_cyan">Trắng / cyan · bản cũ</option><option value="white_cyan_yellow">Trắng / cyan / vàng</option></select></label>
          <div className="grid">{numberField('maskDilation','Nở mask mỗi phía (px)',{max:15})}{numberField('maskBrightness','Ngưỡng sáng nét trắng',{max:254})}</div>
          <button id="legacyPreset" type="button" onClick={legacyPreset}>Nạp preset source_STTN_15s</button>
          <p className="hint">Preset giữ mask trắng/cyan nở 3 px, lân cận ±5, tham chiếu cách 10 và CRF 17. Chia dải/ghép theo Yao; video cũ dùng 3 tile riêng nên kết quả có thể khác. Preview có ảnh mask để kiểm tra trước.</p>
        </section>}
        <section><h2>02 <span>Vùng cần xoá · ROI</span></h2><div className="grid four">{['X', 'Y', 'Rộng', 'Cao'].map((label, i) => <label key={label}>{label}<input id={roiFields[i]} type="number" min={i > 1 ? 1 : 0} value={roiText[i]} required onChange={event => changeROI(i, event.target.value)} onBlur={() => video && setROIText(roiPixels(roi, video))} /></label>)}</div>
          <p className="hint">Đỏ = vùng cần xoá. Chọn khung đỏ để kéo cả vùng hoặc kéo tay nắm ở cạnh/góc để đổi kích thước.</p><label className="check"><input id="showContext" type="checkbox" checked={showContext} disabled={contextLocked} onChange={event => { setShowContext(event.target.checked); if (!event.target.checked) chooseMode('roi'); }} /> Hiện vùng ảnh quanh ROI</label></section>
        <section><h2>03 <span>Ảnh quanh ROI</span></h2>{contextLocked&&<p className="hint">Model tự tính dải ảnh theo mask như mã Yao. Khung ngữ cảnh kéo thả dùng cho MI-GAN/AUTO.</p>}<div className="grid">{numberField('contextLeft', 'Thêm bên trái (px)', { max: 4096, disabled: contextLocked })}{numberField('contextRight', 'Thêm bên phải (px)', { max: 4096, disabled: contextLocked })}{numberField('contextTop', 'Thêm phía trên (px)', { max: 4096, disabled: contextLocked })}{numberField('contextBottom', 'Thêm phía dưới (px)', { max: 4096, disabled: contextLocked })}</div>
          <p className="hint">Khung xanh là tổng vùng ảnh quanh ROI. Kéo từng cạnh độc lập hoặc di chuyển khung xanh; khung luôn bao quanh vùng xoá. Khi chia tile, mỗi tile lấy phần ngữ cảnh tương ứng.</p>
          <div className="grid">{numberField('tileWidth', 'Chiều rộng tile (px)', { max: 4096, disabled: temporal })}{numberField('overlap', 'Chồng lấn tile (px)', { max: 2048, disabled: temporal })}</div>{numberField('feather', 'Làm mềm mép ROI (px)', { max: 64, disabled: contextLocked })}<p className="hint">MI-GAN: tile 512 × 512. AUTO: crop ngữ cảnh 640 × 120. DET: dải tự tính từ mask 432 × 240, không dùng feather ROI. Feather lớn có thể giữ lại viền chữ.</p></section>
        <section><h2>04 <span>Thời gian & FPS</span></h2><div className="grid">{numberField('start', 'Bắt đầu (giây)', { step: .01 })}{numberField('duration', 'Độ dài (0 = đến cuối)', { max: 86400, step: .01 })}</div>{numberField('fps', 'FPS đầu ra / xử lý', { max: 120, step: .001 })}<p className="hint">0 = giữ FPS gốc. Chọn 15 FPS → xử lý mọi frame của bản 15 FPS, giữ thời lượng và âm thanh.</p>
          <fieldset id="temporalFields" disabled={!temporal}><legend>Ngữ cảnh thời gian · STTN</legend>{(masked||yao)&&<label className="check"><input id="allReferences" type="checkbox" checked={Number(params.refCount)<0} onChange={e=>change('refCount',e.target.checked?-1:4)} /> Lấy tất cả tham chiếu theo khoảng cách · như Yao</label>}<div className="grid">{numberField('refCount', 'Frame tham chiếu tối đa', { max: 24, disabled: (masked||yao) && Number(params.refCount)<0 })}{numberField('refStride', 'Khoảng cách tham chiếu', { min: 1, max: 120 })}</div><div className="grid">{numberField('neighborRadius', 'Frame lân cận mỗi phía', { min: 1, max: 10 })}{numberField('batchFrames', 'Frame mỗi nhóm', { min: 10, max: 150 })}</div>{numberField('sceneThreshold', 'Ngưỡng chuyển cảnh (0 = tắt)', { max: 255, disabled: masked })}
            <p id="temporalHint" className="hint">{yao ? `AUTO Yao: nhóm tối đa ${params.batchFrames}, lân cận ±${params.neighborRadius}, tham chiếu cách ${params.refStride}; ${Number(params.refCount)<0?'lấy tất cả':'tối đa '+params.refCount}. Cắt nhóm ở chuyển cảnh, trộn dự đoán 50/50.` : masked ? `Yao STTN_DET: mỗi nhóm ${params.batchFrames} frame, lân cận ±${params.neighborRadius}, tham chiếu cách ${params.refStride} frame; ${Number(params.refCount)<0?'lấy tất cả ứng viên':'tối đa '+params.refCount}. Không áp dụng tách cảnh bên trong nhóm.` : temporal ? `Khoảng cách ${params.refStride} frame ≈ ${(Number(params.refStride) / processingFPS).toFixed(3)}s ở ${processingFPS.toFixed(2)} FPS. Lân cận ±${params.neighborRadius} frame, cộng tối đa ${params.refCount} tham chiếu trong mỗi cảnh/nhóm. Cảnh ngắn hoặc loại trùng có thể làm số thực tế ít hơn. 0 tham chiếu vẫn dùng frame lân cận.` : 'Chọn STTN để dùng frame trước/sau. MI-GAN không dùng các thông số này.'}</p></fieldset></section>
        <section><h2>05 <span>Thiết bị & xuất video</span></h2><div className="grid"><label>Thiết bị<select id="device" value={params.device} onChange={event => change('device', event.target.value)}><option value="auto">Auto · GPU nếu có</option><option value="cuda">GPU · bắt buộc CUDA</option><option value="cpu" disabled={onnxFP16}>CPU</option></select></label>{numberField('crf', 'CRF (thấp = nét hơn)', { max: 40 })}</div>
          <label>Preset mã hoá<select id="preset" value={params.preset} onChange={event => change('preset', event.target.value)}>{['ultrafast', 'fast', 'medium', 'slow'].map(preset => <option key={preset}>{preset}</option>)}</select></label><div className="row"><button id="preview" type="button" onClick={() => run('frame')} disabled={busy}>Preview 1 frame</button><button id="run" type="submit" className="primary" disabled={busy}>Xử lý video</button></div><button id="cancel" type="button" className="danger" onClick={cancel} disabled={!activeJobId}>Huỷ job</button></section>
      </form>
    </aside><article>
      <section className="viewer"><div className="section-head"><h2>Chỉnh vùng trên video</h2><span className="hint">Kéo bên trong để di chuyển · kéo cạnh/góc để đổi kích thước</span></div><div className="edit-toolbar" role="group" aria-label="Chọn khung cần chỉnh"><button id="editROI" className="edit-roi" aria-pressed={editMode === 'roi'} onClick={() => chooseMode('roi')}>Vùng xoá</button><button id="editContext" disabled={contextLocked} className="edit-context" aria-pressed={editMode === 'context'} onClick={() => chooseMode('context')}>Ảnh quanh ROI</button><button id="redraw" aria-pressed={redraw} onClick={() => setRedraw(old => !old)}>Vẽ lại khung</button><span id="editHint" className="hint">{redraw ? 'Kéo để vẽ khung mới · Escape để huỷ' : editMode === 'roi' ? 'Đang chỉnh vùng xoá · khung đỏ' : 'Đang chỉnh ảnh quanh ROI · khung xanh'}</span></div>
        <div id="stage"><video id="source" ref={videoRef} src={video?.url} playsInline preload="metadata" onTimeUpdate={event => setCurrentTime(event.currentTarget.currentTime)} onPlay={() => setPlaying(true)} onPause={() => setPlaying(false)} onError={() => setBrowserNote('Trình duyệt không phát được codec này. Backend vẫn có thể đọc; dùng MP4 H.264 để vẽ ROI trực tiếp.')} />
          <RoiOverlay videoRef={videoRef} video={video} roi={roi} padding={padding} editMode={editMode} showContext={showContext&&!contextLocked} redraw={redraw} busy={busy} onROIChange={updateROI} onPaddingChange={updatePadding} onModeChange={chooseMode} onRedrawChange={setRedraw} />{!video && <div id="empty">Mở video để bắt đầu</div>}</div>
        <div className="transport"><button id="play" onClick={async () => { if (!video) return; if (videoRef.current.paused) { try { await videoRef.current.play(); } catch (error) { message(error.message, true); } } else videoRef.current.pause(); }}>{playing ? 'Ⅱ Dừng' : '▶ Phát'}</button><input id="seek" type="range" min={0} max={video ? Math.max(0, video.duration - 1 / video.fps) : 1} step="0.01" value={currentTime} onChange={event => { if (video) { videoRef.current.pause(); videoRef.current.currentTime = Number(event.target.value); setCurrentTime(Number(event.target.value)); } }} /><span id="time">{currentTime.toFixed(2)} / {(video?.duration || 0).toFixed(2)}s</span><button id="useTime" onClick={() => change('start', currentTime.toFixed(3))}>Lấy mốc hiện tại</button></div><p id="browserNote" className="hint">{browserNote}</p></section>
      <section id="jobPanel"><div className="section-head"><h2 id="status">{job?.stage || 'Sẵn sàng'}</h2><span id="percent">{job ? `${job.progress || 0}%` : ''}</span></div><progress id="progress" value={job?.progress || 0} max={100} /><p id="message" role="status" aria-live="polite" className={`hint${notice.error ? ' error' : ''}`}>{notice.text}</p><Metrics job={job} /></section>
      <section><div className="section-head"><h2>So sánh cùng một frame</h2><div className="row"><label className="check"><input id="zoom" type="checkbox" checked={zoom} onChange={event => setZoom(event.target.checked)} /> Chỉ xem ROI</label><button id="sync" onClick={syncOriginalResult}>Đồng bộ video trước/sau</button></div></div><ImageComparison entry={lastResult} zoom={zoom} />{lastResult?.urls['mask_overlay.png']&&<details open><summary>Mask nét chữ của frame đầu · đỏ là vùng được sửa</summary><img id="maskOverlay" src={lastResult.urls['mask_overlay.png']} alt="Mask nét chữ" style={{width:'100%',maxHeight:280,objectFit:'contain'}} /></details>}<p className="hint">Ảnh là frame đầu của lượt hoàn tất gần nhất. Đánh giá thêm video để nhận ra nhấp nháy giữa các frame.</p><video id="result" ref={resultRef} src={lastResult?.urls['result.mp4']} controls playsInline hidden={!lastResult?.urls['result.mp4']} /><div id="links" className="row">{['result.mp4', 'report.txt', 'after.png', 'mask.png'].filter(name => lastResult?.urls[name]).map(name => <a className="download" href={lastResult.urls[name]} download={name === 'result.mp4' ? `${exportName(lastResult)}.mp4` : name === 'report.txt' ? `${exportName(lastResult)}.txt` : `${exportName(lastResult)}_${name}`} key={name}>{name === 'report.txt' ? 'Tải báo cáo' : name === 'result.mp4' ? 'Tải video' : `Tải ${name}`}</a>)}</div></section>
        <RunHistory entries={history} onRefresh={refreshHistory} busy={busy} onSelect={entry => { setLastResult(entry); setJob(entry); }} onError={text => message(text, true)} />
    </article></main><footer>MI-GAN: từng ảnh · STTN ONNX (VideoWipe): nhiều frame · chạy trên máy của bạn. Tham số STTN chỉ có hiệu lực khi chọn STTN.</footer>
  </>;
}
