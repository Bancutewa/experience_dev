import unittest
from unittest.mock import patch
from types import SimpleNamespace
import numpy as np
from backend.app import Settings,MODEL_FOLDERS
from backend import sttn_onnx


class OnnxFP16Test(unittest.TestCase):
    def test_graph_io_precision_controls_array_dtype(self):
        class RecordingSession:
            def __init__(self,kind):
                self.kind=kind
            def get_inputs(self):
                return [SimpleNamespace(name='input',type=self.kind)]
            def run(self,outputs,feed):
                return [feed['input']]
        a=np.ones((2,3),np.float32)
        self.assertEqual(sttn_onnx.run(RecordingSession('tensor(float16)'),a).dtype,np.float16)
        self.assertEqual(sttn_onnx.run(RecordingSession('tensor(float)'),a).dtype,np.float32)

    def test_fp16_rejects_cpu_instead_of_claiming_half_precision(self):
        sttn_onnx.release()
        with self.assertRaisesRegex(RuntimeError,'CUDA'):
            sttn_onnx.session('cpu',precision='fp16')

    def test_separate_model_keeps_identical_temporal_settings(self):
        options=dict(video_id='test',roi=(.1,.7,.8,.2),reference_count=3,reference_stride=20,neighbor_radius=5,batch_frames=50)
        fp32=Settings(model='sttn_onnx',**options)
        fp16=Settings(model='sttn_onnx_fp16',**options)
        self.assertEqual(fp32.model_dump(exclude={'model'}),fp16.model_dump(exclude={'model'}))
        self.assertNotEqual(MODEL_FOLDERS['sttn_onnx'],MODEL_FOLDERS['sttn_onnx_fp16'])
