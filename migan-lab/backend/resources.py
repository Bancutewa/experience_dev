"""Low overhead resource samples; importing this module never loads a model."""
import subprocess
import sys
import psutil

MIB = 1024 ** 2


def ram_sample(process):
    backend = process.memory_info().rss / MIB
    children = 0.
    for child in process.children(recursive=True):
        try:
            children += child.memory_info().rss / MIB
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    memory = psutil.virtual_memory()
    return dict(ram_mb=backend, child_ram_mb=children, app_ram_mb=backend + children,
                system_ram_used_mb=(memory.total-memory.available)/MIB,
                system_ram_available_mb=memory.available/MIB,
                system_ram_total_mb=memory.total/MIB, system_ram_percent=memory.percent)


def gpu_sample():
    try:
        result = subprocess.run(
            ['nvidia-smi', '--query-gpu=memory.used,memory.total,utilization.gpu',
             '--format=csv,noheader,nounits', '--id=0'],
            capture_output=True, text=True, timeout=2,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        used, total, utilization = map(float, result.stdout.strip().split(','))
        return dict(gpu_device_mb=used, gpu_total_mb=total, gpu_utilization_percent=utilization)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return dict(gpu_device_mb=None, gpu_total_mb=None, gpu_utilization_percent=None)


def torch_sample():
    torch = sys.modules.get('torch')
    cuda = getattr(torch, 'cuda', None)
    if cuda is None or not getattr(cuda, 'is_initialized', lambda: False)():
        return {}
    return dict(torch_allocated_mb=cuda.memory_allocated(0)/MIB,
                torch_reserved_mb=cuda.memory_reserved(0)/MIB)


def update_peaks(samples):
    for current, peak in [('ram_mb','peak_ram_mb'),('app_ram_mb','peak_app_ram_mb'),
                          ('gpu_device_mb','peak_gpu_device_mb'),
                          ('torch_allocated_mb','peak_torch_allocated_mb'),
                          ('torch_reserved_mb','peak_torch_reserved_mb')]:
        if samples.get(current) is not None:
            samples[peak] = max(samples.get(peak) or 0, samples[current])
