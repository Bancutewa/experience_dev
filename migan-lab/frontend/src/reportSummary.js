export const formatNumber = (value, digits = 2) => value == null ? '—' : Number(value).toLocaleString('vi-VN', { maximumFractionDigits: digits });
export const formatMemory = value => value == null ? '—' : `${formatNumber(value / 1024)} GiB`;

export function taskSummary(job) {
  if (job?.summary) return job.summary;
  const m = job?.metrics || {};
  const seconds = m.total_seconds ?? m.elapsed_seconds;
  const frames = m.frames ?? job?.processed_frames ?? 0;
  return {
    seconds, frames, total_frames: job?.total_frames,
    fps: seconds > 0 ? frames / seconds : null,
    ram_peak_mib: m.peak_app_ram_mb ?? m.peak_ram_mb,
    ram_scope: m.peak_app_ram_mb == null ? 'backend' : 'app',
    ram_current_mib: m.app_ram_mb ?? m.ram_mb,
    gpu_mean_percent: m.mean_gpu_utilization_percent, gpu_peak_percent: m.peak_gpu_utilization_percent,
    gpu_current_percent: m.gpu_utilization_percent,
    vram_peak_mib: m.peak_gpu_device_mb, vram_current_mib: m.gpu_device_mb,
  };
}

export function shortReport(job) {
  const s = taskSummary(job);
  return `${formatNumber(s.seconds)} s · ${formatNumber(s.frames, 0)} frame · ${formatNumber(s.fps)} FPS · RAM ${formatMemory(s.ram_peak_mib)} · GPU ${formatNumber(s.gpu_mean_percent)}% TB · VRAM ${formatMemory(s.vram_peak_mib)}`;
}

export const exportName = job => job.export_name || job.folder_name || job.id;
