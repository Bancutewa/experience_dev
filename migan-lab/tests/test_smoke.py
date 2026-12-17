"""Integration test with real MI-GAN weights, no mocked inference."""
import tempfile
import time
import unittest
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

from backend.app import app, DATA, job_folder


class SmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.temp.name) / "fixture.mp4"
        writer = cv2.VideoWriter(str(cls.path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (320, 240))
        assert writer.isOpened()
        for index in range(20):
            frame = np.zeros((240, 320, 3), np.uint8)
            frame[:] = [65, 100, 140]
            cv2.circle(frame, (40 + index * 3, 80), 20, (180, 130, 50), -1)
            cv2.putText(frame, "SUBTITLE", (45, 205), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 255), 2)
            writer.write(frame)
        writer.release()
        cls.client = TestClient(app)
        response = cls.client.post("/api/videos/local", json={"path": str(cls.path)})
        assert response.status_code == 200, response.text
        cls.vid = response.json()["id"]

    @classmethod
    def tearDownClass(cls):
        cls.client.close()
        cls.temp.cleanup()

    def test_real_inference_api_and_video(self):
        payload = dict(video_id=self.vid, mode="clip", roi=[.1, .7, .8, .2], start=.2,
                       duration=1.2, fps=5, context_x=32, context_y=32,
                       tile_width=128, tile_overlap=32, device="cpu")
        invalid = self.client.post("/api/jobs", json={**payload, "roi": [.9, .7, .8, .2]})
        self.assertEqual(invalid.status_code, 422)
        response = self.client.post("/api/jobs", json=payload)
        self.assertEqual(response.status_code, 202, response.text)
        jid = response.json()["id"]
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            result = self.client.get(f"/api/jobs/{jid}").json()
            if result["status"] in {"done", "error", "cancelled"}:
                break
            time.sleep(.1)
        self.assertEqual(result["status"], "done", result)
        before = cv2.imread(str(job_folder(jid) / "before.png"))
        after = cv2.imread(str(job_folder(jid) / "after.png"))
        outside = np.ones((240, 320), bool)
        outside[168:216, 32:288] = False
        self.assertTrue(np.array_equal(before[outside], after[outside]), "Pixels outside ROI changed")
        self.assertGreater(float(np.abs(before.astype(float)-after.astype(float)).sum()), 0)
        cap = cv2.VideoCapture(result['output_path'])
        self.assertEqual(round(cap.get(cv2.CAP_PROP_FPS)), 5)
        self.assertEqual(round(cap.get(cv2.CAP_PROP_FRAME_COUNT)), 6)
        self.assertEqual(round(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), 320)
        cap.release()
        self.assertEqual(self.client.get(result["urls"]["report.json"]).status_code, 200)
        # Check source byte range support required by HTML video seeking.
        self.assertEqual(self.client.get(f"/api/videos/{self.vid}/content", headers={"Range": "bytes=0-31"}).status_code, 206)
        print("\nMI-GAN real inference smoke metrics:", result["metrics"])


if __name__ == "__main__":
    unittest.main()
