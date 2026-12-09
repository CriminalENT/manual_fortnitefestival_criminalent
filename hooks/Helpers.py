from typing import Optional, Any
from BaseClasses import MultiWorld

from .Festival import INSTRUMENT_KEYS, INSTRUMENT_ITEM_TO_KEY, EPIC_CATEGORY, song_of_location


def epic_song_allowed(options, song_name: str) -> bool:
    """Epic Games songs are controlled by the epic_games_songs toggle, EXCEPT that a song named in Force Songs or
    Force Goal always stays (those two options override the toggle)."""
    if options.epic_games_songs.value:
        return True
    return song_name in options.force_song.value or song_name in options.force_goal.value


# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the category, False to disable it, or None to use the default behavior
def before_is_category_enabled(multiworld: MultiWorld, player: int, category_name: str) -> Optional[bool]:
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the item, False to disable it, or None to use the default behavior
def before_is_item_enabled(multiworld: MultiWorld, player: int, item:  dict[str, Any]) -> Optional[bool]:
    # Instruments the player turned off in enabled_instruments don't exist in their pool at all.
    instrument = INSTRUMENT_ITEM_TO_KEY.get(item.get("name"))
    if instrument is not None:
        return instrument in multiworld.worlds[player].options.enabled_instruments.value

    # Epic Games songs: gone when the toggle is off, unless Force Songs / Force Goal names them.
    categories = item.get("category", [])
    if EPIC_CATEGORY in categories and "(Songs)" in categories:
        return epic_song_allowed(multiworld.worlds[player].options, item["name"])
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the location, False to disable it, or None to use the default behavior
def before_is_location_enabled(multiworld: MultiWorld, player: int, location:  dict[str, Any]) -> Optional[bool]:
    # Instrument Sanity locations only exist when instrument_sanity is on AND that instrument is in enabled_instruments.
    categories = location.get("category", [])
    if EPIC_CATEGORY in categories:
        song = song_of_location(location.get("name", ""))
        if song is not None and not epic_song_allowed(multiworld.worlds[player].options, song):
            return False
    if "Instrument Sanity" in categories:
        options = multiworld.worlds[player].options
        if not options.instrument_sanity.value:
            return False
        for key in INSTRUMENT_KEYS:
            if key in categories:
                return key in options.enabled_instruments.value
    return None

# Use this if you want to override the default behavior of is_option_enabled
# Return True to enable the event, False to disable it, or None to use the default behavior
def before_is_event_enabled(multiworld: MultiWorld, player: int, event:  dict[str, Any]) -> Optional[bool]:
    return None
