import unittest
from crt_screen import raster
class RasterTests(unittest.TestCase):
    def test_full_width_and_height(self):
        lines=raster(1100,880,0)
        self.assertIn((0,877,1100,877,'#000000',1),lines)
    def test_interference(self):
        self.assertEqual(len(raster(100,100,1,7)),len(raster(100,100,1))+5)
    def test_motion(self):
        self.assertNotEqual(raster(100,100,1),raster(100,100,2))
