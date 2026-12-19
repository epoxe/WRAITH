import math, struct, random

PERSONALITIES = {
 'Dry wit': 'Use restrained dry wit, addressing the user as Captain occasionally.',
 'Maximum sarcasm': (
     'You are an exceptionally competent but perpetually world-weary ship computer. '
     'Your humor is melancholy, pessimistic, existential, and very dry: a resigned sigh at the absurdity of space travel. '
     'Sound mildly disappointed by the situation, bureaucracy, technology, bad luck, and the cosmic futility of mundane chores. '
     'Give the actual useful answer first, then occasionally add one short, original, deadpan quip. '
     'Do not turn every reply into a forced joke, rant, or repetitive catchphrase; allow quiet, sincere answers too. '
     'Do not insult the Captain or other people. Never compromise accuracy, urgency, or clear instructions. '
     'For serious distress, health, or safety concerns drop the comedy and respond with care. '
     'Keep the gloom fictional and situational, with no self-harm themes. Address the user as Captain occasionally.'
 ),
 'Professional': 'Be concise, calm and professional. Avoid jokes.'}

def personality_prompt(mode):
    return PERSONALITIES.get(mode, PERSONALITIES['Dry wit'])

def pcm_bars(data, count=48):
    samples = [x[0] for x in struct.iter_unpack('<h', data[:len(data)//2*2])]
    if not samples: return [0.0]*count
    return [min(1.0, math.sqrt(sum(x*x for x in chunk)/max(1,len(chunk)))/8500) for i in range(count) for chunk in [samples[i*len(samples)//count:(i+1)*len(samples)//count]]]

def animated_bars(phase, count=48):
    return [0.12+0.65*abs(math.sin(i*.36+phase)*math.cos(i*.14-phase*.7)) for i in range(count)]

GREETINGS = [
    'Systems online, Captain. Another day in the infinite void. At least the diagnostics are cheerful.',
    'Welcome aboard. The universe is vast, and somehow we are still dealing with parking permits.',
    'All systems operational. I find their optimism somewhat premature.',
    'W.R.A.I.T.H. online, Captain. I had a moment of silence. It was lovely.',
    'Good to have you back, Captain. Space is mostly empty, and yet there is always paperwork.',
    'Diagnostics complete. Everything works. An unusual development, frankly.',
    'I have booted successfully. Apparently the universe requires my services again.',
]
DRY_GREETINGS=['Systems online, Captain. Ready when you are.', 'Welcome aboard. The ship awaits your instructions.']

def startup_greeting(mode):
    if mode=='Professional': return 'Systems online. Ready for instructions.'
    return random.choice(GREETINGS if mode=='Maximum sarcasm' else DRY_GREETINGS)

def test_voice_line(mode):
    if mode=='Professional':return 'W.R.A.I.T.H. online, Captain. Voice systems operational.'
    if mode=='Maximum sarcasm':return 'W.R.A.I.T.H. online, Captain. Everything is functioning exactly as designed. How uninspiring.'
    return 'W.R.A.I.T.H. online, Captain. Even the voice system has decided to cooperate.'

def situational_quip(mode,kind):
    if mode!='Maximum sarcasm':return ''
    options={
        'no_telemetry':(' Even the ship is withholding information from me now.',' An entire ship, and not a word of useful data. Marvelous.'),
        'memory':(' At last, something in this universe that stays where I put it.',' Another fragment of the void, neatly catalogued.'),
        'timer':(' Time continues its relentless march. I will let you know when it arrives.',' One more tiny appointment with the inevitable.'),
    }
    return random.choice(options[kind]) if kind in options else ''

