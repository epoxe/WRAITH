import unittest, random,struct
from droid_chirps import ChirpClock,synthesize_chirp,synthesize_sound,SOUNDS,CombatCue,play_chirp
class ChirpTests(unittest.TestCase):
    def test_interval(self):
        clock=ChirpClock(random.Random(5))
        self.assertFalse(clock.poll(0,True,True))
        self.assertGreaterEqual(clock.deadline,120)
        self.assertLessEqual(clock.deadline,180)
        d=clock.deadline
        self.assertFalse(clock.poll(d-1,True,True))
        self.assertTrue(clock.poll(d,True,True))
        self.assertFalse(clock.poll(d+1,True,True))
    def test_defer_while_active(self):
        c=ChirpClock(random.Random(1));c.poll(0,True,True)
        self.assertFalse(c.poll(200,True,False));self.assertTrue(c.poll(220,True,True))
        self.assertGreaterEqual(c.deadline,340)
    def test_disabled_reset(self):
        c=ChirpClock(random.Random(4));c.poll(0,True,True);self.assertFalse(c.poll(200,False,True))
        self.assertIsNone(c.deadline);self.assertFalse(c.poll(250,True,True))
    def test_pcm_bounds_and_duration(self):
        for name in SOUNDS:
            for seed in range(4):
                raw=synthesize_sound(name,16000,1,random.Random(seed))
                samples=struct.unpack('<%dh'%(len(raw)//2),raw)
                self.assertGreater(len(samples),1600)
                self.assertLess(len(samples),16000)
                self.assertLessEqual(max(abs(s) for s in samples),7209)
                self.assertTrue(any(samples))
                self.assertEqual(samples[0],0);self.assertEqual(samples[-1],0)
    def test_muted(self):
        for name in (*SOUNDS,'idle'):
            self.assertFalse(any(synthesize_sound(name,16000,0,random.Random(1))))
    def test_acknowledgment_short_and_random(self):
        outputs=[synthesize_sound('received',16000,1,random.Random(i)) for i in range(10)]
        self.assertTrue(all(.19 < len(x)/32000 < .30 for x in outputs))
        self.assertEqual(len(set(outputs)),10)
    def test_acknowledgment_muted(self):
        self.assertFalse(any(synthesize_chirp(16000,0,random.Random(1),acknowledgment=True)))
    def test_distinct_sounds(self):
        self.assertEqual(len({synthesize_sound(name,16000,1,random.Random(2)) for name in SOUNDS}),len(SOUNDS))
    def test_combat_once_per_episode_and_cooldown(self):
        c=CombatCue()
        self.assertFalse(c.poll(0,False,1,True))
        self.assertTrue(c.poll(1,True,1,True))
        self.assertFalse(c.poll(2,True,1,True))
        self.assertFalse(c.poll(3,False,1,True))
        self.assertFalse(c.poll(4,True,1,True))
        self.assertFalse(c.poll(50,False,1,True))
        self.assertTrue(c.poll(51,True,1,True))
    def test_combat_waits_for_quiet_and_expires(self):
        c=CombatCue()
        self.assertFalse(c.poll(0,True,1,False))
        self.assertFalse(c.poll(2,True,1,False))
        self.assertTrue(c.poll(3,True,1,True))
        c=CombatCue()
        self.assertFalse(c.poll(0,True,1,False))
        self.assertFalse(c.poll(9,True,1,True))
    def test_combat_cue_disabled(self):
        c=CombatCue()
        self.assertFalse(c.poll(0,True,1,True,False))
        self.assertFalse(c.poll(1,True,1,True,True))
    def test_abort_during_priority_warning(self):
        from unittest.mock import Mock,MagicMock,patch
        from types import SimpleNamespace
        device=MagicMock();stream=device.RawOutputStream.return_value.__enter__.return_value
        device.query_devices.return_value={'default_samplerate':16000}
        stop=Mock(side_effect=[False,False,True])
        with patch.dict('sys.modules',{'sounddevice':device}):
            play_chirp(1,kind='combat',stop=stop)
        stream.write.assert_called_once()
        stream.abort.assert_called_once()
