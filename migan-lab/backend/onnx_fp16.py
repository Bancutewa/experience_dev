"""Locally derived FP16 graphs from the checksum-pinned VideoWipe release."""
import json
import time
from pathlib import Path
from .model_files import ROOT, FILES, ensure_sttn, digest

FOLDER=ROOT/'models/sttn-videowipe-fp16'
RECIPE='videowipe-v0.1.0-fp16-io-v1'
CONVERTER_VERSION='1.16.0'


def valid_bundle(folder=FOLDER):
    folder=Path(folder)
    try:
        manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        if manifest.get('recipe')!=RECIPE or manifest.get('source_sha256')!=FILES:
            return False
        files=manifest.get('files',{})
        if set(files)!={f'sttn_{name}.onnx' for name in ('encoder','transformer','decoder')}:
            return False
        return all((folder/name).is_file() and digest(folder/name)==info['sha256'] for name,info in files.items())
    except (OSError,ValueError,KeyError,TypeError):
        return False


def convert_models(source,output):
    import onnx
    import onnxconverter_common
    from onnxconverter_common import float16
    source,output=Path(source),Path(output)
    for name,expected in FILES.items():
        if digest(source/name)!=expected:
            raise RuntimeError(f'Graph FP32 gốc không khớp checksum: {name}')
    output.mkdir(parents=True,exist_ok=True)
    manifest=dict(recipe=RECIPE,source_sha256=FILES,converter=dict(onnx=onnx.__version__,onnxconverter_common=onnxconverter_common.__version__,keep_io_types=False,blocked_ops=float16.DEFAULT_OP_BLOCK_LIST),files={})
    for name in ('encoder','transformer','decoder'):
        filename=f'sttn_{name}.onnx'
        print('Converting',filename,flush=True)
        model=onnx.load(str(source/filename),load_external_data=True)
        converted=float16.convert_float_to_float16(model,keep_io_types=False)
        onnx.checker.check_model(converted)
        temporary=output/(filename+'.tmp')
        onnx.save_model(converted,str(temporary),save_as_external_data=False)
        temporary.replace(output/filename)
        manifest['files'][filename]=dict(sha256=digest(output/filename),bytes=(output/filename).stat().st_size,
                                         input_types=[i.type.tensor_type.elem_type for i in converted.graph.input],
                                         output_types=[i.type.tensor_type.elem_type for i in converted.graph.output])
        del model,converted
    manifest['created_at']=time.time()
    temporary=output/'manifest.tmp'
    temporary.write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    temporary.replace(output/'manifest.json')
    return output


def ensure_fp16():
    if valid_bundle():
        return FOLDER
    try:
        return convert_models(ensure_sttn(),FOLDER)
    except ImportError as exc:
        raise RuntimeError('Chạy setup-sttn-onnx-fp16.cmd để tạo graph FP16 trước.') from exc


if __name__=='__main__':
    ensure_fp16()
