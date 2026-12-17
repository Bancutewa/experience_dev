"""Small user-facing reports; full metrics/settings remain in report.json."""
MODEL_NAMES={'migan':'MI-GAN','sttn_onnx':'STTN_AUTO ONNX','sttn_onnx_fp16':'STTN_AUTO ONNX','sttn_det':'STTN_DET','sttn_yao':'STTN_AUTO Yao'}


def summarize(job):
    metrics=job.get('metrics',{})
    seconds=metrics.get('total_seconds',metrics.get('elapsed_seconds'))
    frames=metrics.get('frames',job.get('processed_frames',0))
    return dict(seconds=seconds,frames=frames,total_frames=job.get('total_frames'),
                fps=round(frames/seconds,2) if seconds and seconds>0 else None,
                ram_peak_mib=metrics.get('peak_app_ram_mb',metrics.get('peak_ram_mb')),
                ram_scope='app' if metrics.get('peak_app_ram_mb') is not None else 'backend',
                ram_current_mib=metrics.get('app_ram_mb',metrics.get('ram_mb')),
                gpu_mean_percent=metrics.get('mean_gpu_utilization_percent'),
                gpu_peak_percent=metrics.get('peak_gpu_utilization_percent'),
                gpu_current_percent=metrics.get('gpu_utilization_percent'),
                vram_peak_mib=metrics.get('peak_gpu_device_mb'),vram_current_mib=metrics.get('gpu_device_mb'))


def report_text(job):
    summary=summarize(job)
    def number(value,unit=''):
        return 'Chưa ghi nhận' if value is None else f'{value:,.2f} {unit}'.strip()
    def memory(value):
        return 'Chưa ghi nhận' if value is None else f'{value/1024:.2f} GiB'
    name=MODEL_NAMES.get(job.get('settings',{}).get('model'),job.get('model','—'))
    precision=job.get('runtime',{}).get('precision')
    if precision:
        name+=f' · {precision.upper()}'
    state={'done':'Hoàn tất','cancelled':'Đã huỷ','error':'Có lỗi'}.get(job.get('status'),job.get('stage','Đang chạy'))
    return '\n'.join([
        f'BÁO CÁO · {name}',f'Task: {job.get("export_name",job.get("folder_name",job.get("id","—")))}',
        f'Trạng thái: {state}', '',
        f'Thời gian tổng: {number(summary["seconds"],"s")}',
        f'Frame đã xử lý: {summary["frames"]:,}',
        f'FPS xử lý: {number(summary["fps"],"frame/s")}',
        f'RAM đỉnh ({"app + FFmpeg" if summary["ram_scope"]=="app" else "backend"}): {memory(summary["ram_peak_mib"])}',
        f'GPU sử dụng TB / đỉnh: {number(summary["gpu_mean_percent"],"%")} / {number(summary["gpu_peak_percent"],"%")}',
        f'VRAM đỉnh (toàn GPU): {memory(summary["vram_peak_mib"])}', '',
        'FPS = frame đã xử lý / thời gian tổng, gồm nạp model và xuất video.',
        'RAM/VRAM là đỉnh lấy mẫu; GPU/VRAM toàn thiết bị gồm ứng dụng khác.',
        f'Video: {job.get("output_path","—")}',
    ])+'\n'
