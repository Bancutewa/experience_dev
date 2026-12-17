import importlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import psutil
from fastapi.testclient import TestClient
from backend.resources import ram_sample, update_peaks

module = importlib.import_module('backend.app')


class HistoryResourcesTest(unittest.TestCase):
    def test_video_and_settings_survive_empty_memory_registry(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(module,'DATA',Path(directory)), patch.object(module,'jobs',{}):
            jid='a'*32;folder=Path(directory)/jid;folder.mkdir()
            (folder/'result.mp4').write_bytes(b'saved-video')
            vid='c'*32
            report=dict(id=jid,status='done',settings=dict(model='sttn_det',reference_stride=20),source=dict(id=vid,path=str(folder/'result.mp4')),urls={'result.mp4':f'/api/jobs/{jid}/result.mp4'})
            (folder/'report.json').write_text(json.dumps(report),encoding='utf-8')
            # Incomplete files must not appear in saved results.
            incomplete=Path(directory)/('b'*32);incomplete.mkdir();(incomplete/'result.mp4').write_bytes(b'partial')
            client=TestClient(module.app)
            entries=client.get('/api/history').json()
            self.assertEqual([item['id'] for item in entries],[jid])
            self.assertEqual(entries[0]['settings']['reference_stride'],20)
            self.assertEqual(client.get(f'/api/jobs/{jid}/result.mp4').content,b'saved-video')
            module.jobs.clear()  # Simulate another backend restart.
            self.assertEqual(client.get(f'/api/jobs/{jid}/report.json').json()['id'],jid)
            with patch.object(module,'videos',{}):
                self.assertEqual(client.get(f'/api/videos/{vid}/content').content,b'saved-video')
            self.assertIsNone(module.saved_job('../outside'))
            renamed=Path(directory)/f'STTN_DET_{jid}'
            folder.rename(renamed);module.jobs.clear()
            entries=client.get('/api/history').json()
            self.assertEqual(len(entries),1)
            self.assertIn('STTN_DET_',entries[0]['output_path'])
            self.assertEqual(client.get(f'/api/jobs/{jid}/result.mp4').content,b'saved-video')

    def test_ram_scope_and_high_water_marks(self):
        sample=ram_sample(psutil.Process())
        self.assertGreater(sample['ram_mb'],0)
        self.assertAlmostEqual(sample['app_ram_mb'],sample['ram_mb']+sample['child_ram_mb'])
        self.assertGreater(sample['system_ram_total_mb'],sample['system_ram_available_mb'])
        update_peaks(sample);peak=sample['peak_ram_mb']
        sample['ram_mb']=0;sample['gpu_device_mb']=None;update_peaks(sample)
        self.assertEqual(sample['peak_ram_mb'],peak)
