import unittest
from backend.app import Settings
from backend.sttn_onnx import references, crop_bounds


class TemporalSelectionTest(unittest.TestCase):
    def test_reference_cap_stride_and_exclusion(self):
        neighbors = list(range(5,16))
        self.assertEqual(references(10,50,neighbors,10,2), [0,20])
        self.assertEqual(references(10,50,neighbors,10,0), [])
        self.assertEqual(references(0,4,list(range(4)),10,4), [])
        refs = references(25,50,list(range(20,31)),10,24)
        self.assertEqual(refs,[0,10,40])

    def test_independent_context_crop_and_legacy_default(self):
        settings = Settings(video_id="test", model="sttn_onnx", roi=[.25,.25,.5,.5], context_padding=[10,20,30,40])
        self.assertEqual(crop_bounds(settings,400,200),(90,30,330,190))
        settings.context_padding=None
        settings.context_x=20; settings.context_y=10
        self.assertEqual(crop_bounds(settings,400,200),(80,40,320,160))


if __name__ == "__main__":
    unittest.main()
