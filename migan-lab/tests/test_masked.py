import unittest
import numpy as np
from pydantic import ValidationError
from backend.app import Settings
from backend.sttn_det import refs, stroke_mask


class MaskedTests(unittest.TestCase):
    def test_reference_grid_and_optional_cap(self):
        self.assertEqual(refs(15,50,list(range(10,21)),10,-1),[0,30,40])
        self.assertEqual(refs(15,50,list(range(10,21)),10,1),[0])
        self.assertEqual(refs(15,50,list(range(10,21)),10,0),[])

    def test_color_mask_does_not_touch_outside_roi(self):
        frame=np.zeros((100,160,3),np.uint8)
        frame[10:90,10:150]=255
        settings=Settings(video_id='test',model='sttn_det',roi=(.25,.25,.5,.5),mask_mode='color',mask_dilation=3)
        mask=stroke_mask(frame,settings)
        expected=np.zeros((100,160),np.uint8);expected[25:75,40:120]=255
        np.testing.assert_array_equal(mask,expected)

    def test_yellow_is_opt_in(self):
        frame=np.zeros((40,60,3),np.uint8);frame[10:20,10:30]=(0,220,240)
        settings=Settings(video_id='test',model='sttn_det',roi=(0,0,1,1),mask_mode='color',mask_dilation=0)
        self.assertFalse(stroke_mask(frame,settings).any())
        settings.mask_color='white_cyan_yellow'
        self.assertEqual(np.count_nonzero(stroke_mask(frame,settings)),200)

    def test_unlimited_reference_only_for_det(self):
        with self.assertRaises(ValidationError):
            Settings(video_id='test',model='sttn_onnx',roi=(0,0,1,1),reference_count=-1)
        self.assertEqual(Settings(video_id='test',model='sttn_det',roi=(0,0,1,1),reference_count=-1).reference_count,-1)
