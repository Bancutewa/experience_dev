import unittest
import numpy as np
from backend.app import Settings
from backend.sttn_yao import SceneBatchReader, context_bands


class YaoAutoTest(unittest.TestCase):
    def settings(self,**options):
        return Settings(video_id='test',model='sttn_yao',roi=(40/1280,592/720,1200/1280,62/720),reference_count=-1,**options)

    def test_legacy_crop_matches_automatic_band(self):
        self.assertEqual(context_bands(self.settings(),1280,720),[(0,480,1280,720)])
        self.assertEqual(context_bands(self.settings(yao_context_mode='manual',context_padding=(40,112,40,66)),1280,720),[(0,480,1280,720)])

    def test_cut_flushes_batch_and_boundary_frame_is_not_lost(self):
        frames=[np.full((720,16,3),0 if i<7 else 200,np.uint8) for i in range(20)]
        reader=SceneBatchReader(lambda i:frames[i],self.settings(scene_threshold=25),1280,720)
        first,cuts=reader.read(0,15,lambda:None)
        self.assertEqual((len(first),cuts),(7,1))
        second,cuts=reader.read(7,20,lambda:None)
        self.assertEqual((len(second),cuts),(13,0))
        self.assertTrue(np.array_equal(second[0],frames[7]))

    def test_scene_detection_retains_state_across_full_batches(self):
        frames=[np.full((720,16,3),0 if i<13 else 200,np.uint8) for i in range(20)]
        reader=SceneBatchReader(lambda i:frames[i],self.settings(scene_threshold=25),1280,720)
        self.assertEqual(len(reader.read(0,10,lambda:None)[0]),10)
        self.assertEqual(len(reader.read(10,20,lambda:None)[0]),3)
        self.assertEqual(len(reader.read(13,20,lambda:None)[0]),7)

    def test_zero_threshold_disables_scene_splitting(self):
        reader=SceneBatchReader(lambda i:np.full((720,16,3),i*10,np.uint8),self.settings(scene_threshold=0),1280,720)
        frames,cuts=reader.read(0,20,lambda:None)
        self.assertEqual((len(frames),cuts),(20,0))
