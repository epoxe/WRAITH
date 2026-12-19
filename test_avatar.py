import unittest,struct
from avatar import *
from PIL import ImageChops
class AvatarTests(unittest.TestCase):
    def test_bounds(self):
        for i in range(30):
            self.assertTrue(portrait(i%4,i%2,i).size==(N,N))
    def test_mouth_shapes(self):
        frames={portrait(m).tobytes() for m in range(4)}
        self.assertEqual(len(frames),4)
        self.assertEqual([mouth_shape(v) for v in [0,.12,.4,.9]],[0,1,2,3])
    def test_blinks_and_glitches(self):
        self.assertNotEqual(portrait(0,True),portrait(0))
        self.assertNotEqual(portrait(0,False,8),portrait(0))
        self.assertEqual(portrait(0,False,8),portrait(0,False,8))
    def test_reaper_expression(self):
        closed,opened=portrait(0),portrait(3)
        self.assertNotEqual(closed,opened)
        x,y,r,b=ImageChops.difference(closed,opened).getbbox()
        self.assertTrue(120<=x<r<=136 and 82<=y<b<=101)
        self.assertEqual(closed,artwork().resize((256,256),Image.Resampling.LANCZOS))
    def test_pcm_envelope(self):
        self.assertEqual(pcm_level(b''),0)
        self.assertEqual(pcm_level(bytes(2048)),0)
        self.assertEqual(pcm_level(struct.pack('<h',12000)*200),1)
        self.assertGreater(pcm_level(struct.pack('<h',3000)*200),0)
    def test_rendering(self):
        from unittest.mock import Mock
        canvas=Mock()
        factory=Mock()
        avatar=PixelAvatar(canvas,photo_factory=factory)
        avatar.render()
        canvas.create_image.assert_called_once()
        self.assertEqual(factory.call_count,1)
        avatar.render();self.assertEqual(factory.call_count,1)
        avatar.render(speaking=True,level=.9)
        canvas.itemconfigure.assert_called_once()
        self.assertEqual(factory.call_count,2)
    def test_raster_size_and_colors(self):
        im=frame_image(portrait(3))
        self.assertEqual(im.size,(256,256))
        self.assertGreater(im.getpixel((128,24))[1],100)
