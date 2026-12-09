"""
Shared constants for the Fortnite Festival manual.

This file deliberately imports NOTHING from the rest of the apworld, so every hook file
(Data, Helpers, Options, World) can import it without causing circular imports.

HOW TO ADD AN INSTRUMENT
    Add one entry to INSTRUMENTS below. That's it:
      * its Instrument Sanity locations ("<song> - <key> Clear") are generated for every song by hooks/Data.py
      * its unlock item(s) are created automatically if they are not already in items.json
      * it automatically becomes a valid value for the `enabled_instruments` option
      * it is automatically included in the "needs every enabled instrument" Song Clear rule
"""

# "key"   -> name used in the enabled_instruments option and in the location name ("<song> - <key> Clear")
# "items" -> the item(s) that must ALL be owned to count as having this instrument.
# The ORDER of this list is the order the locations are generated in.
INSTRUMENTS: list[dict] = [
    {"key": "Drums",  "items": ["Drums"]},
    {"key": "Lead",   "items": ["Lead"]},
    {"key": "Bass",   "items": ["Bass"]},
    {"key": "Vocals", "items": ["Vocals"]},
    {"key": "Pro Drums",  "items": ["Pro Drums"]},
    {"key": "Pro Lead",   "items": ["Pro Lead"]},
    {"key": "Pro Bass",   "items": ["Pro Bass"]},
    {"key": "Pro Vocals", "items": ["Pro Vocals"]},
]

INSTRUMENT_KEYS: list[str] = [i["key"] for i in INSTRUMENTS]
INSTRUMENT_ITEM_TO_KEY: dict[str, str] = {name: i["key"] for i in INSTRUMENTS for name in i["items"]}
ALL_INSTRUMENT_ITEMS: list[str] = list(INSTRUMENT_ITEM_TO_KEY.keys())


def instrument_items_for(keys) -> list[str]:
    """Every item name belonging to the given instrument keys."""
    return [name for i in INSTRUMENTS if i["key"] in keys for name in i["items"]]


# Every suffix a song's locations can end with ("<song> - Song Clear", "<song> - Pro Bass Clear", ...)
_LOCATION_SUFFIXES = [" - Song Clear", " - Song Start"] + [f" - {key} Clear" for key in INSTRUMENT_KEYS]


def song_of_location(location_name: str):
    """The song a location belongs to, or None if it isn't a song location."""
    for suffix in _LOCATION_SUFFIXES:
        if location_name.endswith(suffix):
            return location_name[:-len(suffix)]
    return None


# Names used by the goal logic
GOAL_SONG_ITEM = "Goal Song"          # filler item locked at the goal song, used to hint which song is the goal
SONG_CLEAR_ITEM = "Song Clear"        # item given for clearing a song when goal_type is song_clears
GOAL_EVENT_LOCATION = "0_GOAL_AMOUNT_REACHED"   # the location Manual makes for the "Goal Amount Reached" event

# Category put on every Epic Games song (item + its locations) by data/!JSONGenerator.py.
# The "Epic Games Songs" yaml toggle uses it; Force Songs / Force Goal override the toggle.
EPIC_CATEGORY = "Epic Games"

# Local filler: a copy of the filler item that is added to the player's local_items, so it can only land in their own world.
# The "Local Filler Percentage" option decides how many of the filler items get swapped for this one.
LOCAL_FILLER_ITEM = "500 V-Bucks (Local)"

# Hard cap on how many Full Clear Charts (the goal macguffin) can exist
MAX_MACGUFFINS = 250

# goal_type option values
GOAL_FULL_CLEAR_CHARTS = 0
GOAL_SONG_CLEARS = 1

# Items that are always defined, even if the JSON generator regenerates items.json and wipes them.
EXTRA_ITEMS: list[dict] = (
    [{"name": name, "count": 1, "category": ["(Instruments)"], "progression": True}
     for name in ALL_INSTRUMENT_ITEMS]
    + [{"name": SONG_CLEAR_ITEM, "count": 0, "category": ["(Song Clears)"], "progression": True},
       {"name": LOCAL_FILLER_ITEM, "count": 0, "category": ["(Filler)"], "filler": True}]
)
