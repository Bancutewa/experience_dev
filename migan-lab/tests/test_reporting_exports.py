import importlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.reporting import summarize,report_text

module=importlib.import_module('backend.app')


class ReportingExportsTest(unittest.TestCase):
    def test_summary_uses_total_task_time_and_peak_app_ram(self):
        job=dict(id='a'*32,status='done',settings={'model':'sttn_yao'},metrics=dict(total_seconds=20,frames=100,processing_fps=99,peak_ram_mb=100,peak_app_ram_mb=2048,peak_gpu_device_mb=3072,mean_gpu_utilization_percent=60,peak_gpu_utilization_percent=95))
        result=summarize(job)
        self.assertEqual(result['fps'],5)
        self.assertEqual(result['ram_peak_mib'],2048)
        text=report_text(job)
        self.assertIn('2.00 GiB',text);self.assertIn('3.00 GiB',text);self.assertIn('60.00 % / 95.00 %',text)
        self.assertLess(len(text.splitlines()),20)

    def test_legacy_and_partial_reports_do_not_invent_gpu_measurements(self):
        result=summarize(dict(processed_frames=7,metrics=dict(elapsed_seconds=2,peak_ram_mb=512,gpu_utilization_percent=99)))
        self.assertEqual(result['frames'],7);self.assertEqual(result['fps'],3.5)
        self.assertIsNone(result['gpu_mean_percent']);self.assertIsNone(result['gpu_peak_percent'])
        self.assertEqual(result['ram_scope'],'backend')

    def test_timestamp_folder_filename_and_download_survive_restart(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(module,'DATA',Path(directory)), patch.object(module,'jobs',{}), patch.object(module,'folder_index',{}), patch.object(module,'videos',{'video':{'id':'video','duration':10,'path':'fixture.mp4'}}), patch.object(module.executor,'submit'):
            client=TestClient(module.app)
            result=client.post('/api/jobs',json=dict(video_id='video',model='sttn_yao',roi=[0,0,1,1])).json()
            jid=result['id'];folder=module.job_folder(jid)
            self.assertRegex(folder.name,r'^\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}-\d{3}_STTN_AUTO_YAO$')
            self.assertEqual(result['output_filename'],folder.name+'.mp4')
            result.update(status='done',metrics=dict(total_seconds=2,frames=30),urls={'result.mp4':f'/api/jobs/{jid}/result.mp4'})
            module.output_video(folder,result).write_bytes(b'video')
            (folder/'report.json').write_text(json.dumps(result),encoding='utf-8')
            module.jobs.clear();module.folder_index.clear()
            video=client.get(f'/api/jobs/{jid}/result.mp4')
            self.assertEqual(video.content,b'video');self.assertIn(folder.name+'.mp4',video.headers['content-disposition'])
            report=client.get(f'/api/jobs/{jid}/report.txt')
            self.assertIn('15.00 frame/s',report.text);self.assertIn(folder.name+'.txt',report.headers['content-disposition'])
            self.assertEqual(client.get('/api/history').json()[0]['id'],jid)
            self.assertEqual(client.get(f'/api/jobs/{jid}/report.json').json()['settings']['model'],'sttn_yao')
            mismatched=Path(directory)/('a'*32);mismatched.mkdir()
            (mismatched/'result.mp4').write_bytes(b'other')
            (mismatched/'report.json').write_text(json.dumps(dict(id='b'*32,status='done')),encoding='utf-8')
            self.assertIsNone(module.saved_job('a'*32))
