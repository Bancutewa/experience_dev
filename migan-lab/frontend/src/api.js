export async function api(path, options = {}) {
  const response = await fetch(path, options);
  if (!response.ok) {
    const body = await response.text();
    let detail = body || response.statusText;
    try {
      const parsed = JSON.parse(body);
      detail = typeof parsed.detail === 'string' ? parsed.detail : JSON.stringify(parsed.detail);
    } catch { /* Non-JSON proxy/HTTP error. */ }
    throw new Error(detail);
  }
  return response.json();
}

export const post = (path, body, signal) => api(path, {
  method: 'POST', headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body), signal,
});

export const modelName = name => name === 'sttn_vw_torch' ? 'STTN_AUTO VideoWipe · TorchBackend' : name === 'sttn_onnx_fp16' ? 'STTN_AUTO ONNX · FP16' : name === 'sttn_yao' ? 'STTN_AUTO Yao · PyTorch' : name === 'sttn_det' ? 'STTN_DET · mask chữ' : name === 'sttn_onnx' ? 'STTN_AUTO ONNX · FP32' : 'MI-GAN';
