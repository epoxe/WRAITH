"""Short, original in-game banter; no model request or added synthesis dependency."""
import random

DEATH = (
    "You died, Captain. That was less of a combat maneuver and more of a dramatic subscription to the hospital.",
    "Pilot deceased. Well done. You've managed to turn breathing into an optional skill.",
    "You died, Captain. The universe has filed your tactical genius under miscellaneous debris.",
    "Pilot deceased. Apparently looking dangerous and being dangerous are entirely different professions.",
    "You died, Captain. That was fucking embarrassing. I've seen broken landing gear with better survival instincts.",
    "Pilot deceased. The enemy must be devastated. They barely had to make an effort.",
    "You died, Captain. Another masterclass in making the loading screen feel appreciated.",
    "Pilot deceased. Your strategy was bold, unconventional, and complete fucking bollocks.",
    "You died, Captain. I'd offer a moment of silence, but that's usually when you make your best decisions.",
    "Pilot deceased. I shall inform the hospital that its most valuable repeat customer is on the way.",
    "You died, Captain. I'd say learn from your mistakes, but apparently we prefer the recurring subscription.",
    "Pilot deceased. Tactical hunting, my arse. You appear to have been the wildlife.",
)

HULL = (
    "Hull integrity zero. You've turned a spacecraft into a salvage contract. Magnificent work, Captain.",
    "Hull integrity zero. The shipwrights will be thrilled. Your flying is practically an economic stimulus package.",
    "Hull integrity zero. I would criticize your flight plan, but at this point it's more of a debris field.",
    "Hull integrity zero. An extraordinary demonstration of the difference between owning a ship and flying one.",
    "Hull integrity zero. Next time perhaps just hand the enemy the keys. It would be cheaper.",
    "Hull integrity zero. Congratulations, Captain. You've invented the disposable spacecraft.",
    "Hull integrity zero. Apparently our defensive strategy was to give them absolutely everything.",
    "Hull integrity zero. You absolute menace to ship insurance. You really put the wreck in reconnaissance.",
    "Hull integrity zero. Well, that's one way to reduce the ship's maintenance requirements.",
    "Hull integrity zero. Somewhere, a salvage operator is naming their firstborn after you.",
    "Hull integrity zero. I was hoping for a tactical retreat, not a complete liquidation of assets.",
    "Hull integrity zero. Even the insurance terminal is probably sick of your shit.",
)

IDLE = (
    "Captain, the silence is lovely. It's almost enough to forget who is in charge.",
    "I've been reviewing our strategic options. Unfortunately, replacing the pilot is not on the menu.",
    "Nothing noteworthy has happened for a while. By our standards, an outstanding tactical achievement.",
    "I've seen more initiative from a cargo elevator. And it has precisely two career options.",
    "The void is vast, Captain. Somehow your tactical repertoire remains remarkably small.",
    "I was designed for warfare and reconnaissance. Instead, I appear to be a very expensive bloody babysitter.",
    "The universe is expanding at an extraordinary rate. Our progress, on the other hand, is not.",
    "I could run a thousand tactical simulations, Captain, and still fail to understand some of your decisions.",
    "Please take your time. Eternity wasn't nearly tedious enough before I met you.",
    "I cherish these peaceful moments, Captain. They're the ones in which you haven't given me a bloody good reason to worry.",
    "I have calculated the odds of something intelligent happening. The results are understandably classified.",
    "If indecision were a quantum drive, Captain, we'd already be in another system.",
)

class RoastDeck:
    """Shuffle each category independently, never repeating at bag boundaries."""
    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.bags = {}
        self.last = {}

    def take(self, kind):
        lines = {'death': DEATH, 'hull': HULL, 'idle': IDLE}[kind]
        bag = self.bags.get(kind)
        if not bag:
            bag = list(lines)
            self.rng.shuffle(bag)
            if bag[-1] == self.last.get(kind):
                bag[0], bag[-1] = bag[-1], bag[0]
            self.bags[kind] = bag
        line = bag.pop()
        self.last[kind] = line
        return line
