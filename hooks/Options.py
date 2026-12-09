# Object classes from AP that represent different types of options that you can create
from Options import Option, FreeText, NumericOption, Toggle, DefaultOnToggle, Choice, TextChoice, Range, NamedRange, OptionGroup, PerGameCommonOptions, OptionList, OptionSet
# These helper methods allow you to determine if an option has been set, or what its value is, for any player in the multiworld
from ..Helpers import is_option_enabled, get_option_value
from typing import Type, Any

from .Festival import INSTRUMENT_KEYS, GOAL_FULL_CLEAR_CHARTS, GOAL_SONG_CLEARS, MAX_MACGUFFINS


####################################################################
# NOTE: At the time that options are created, Manual has no concept of the multiworld or its own world.
#       Options are defined before the world is even created.
#
# Example of creating your own option:
#
#   class MakeThePlayerOP(Toggle):
#       """Should the player be overpowered? Probably not, but you can choose for this to do... something!"""
#       display_name = "Make me OP"
#
#   options["make_op"] = MakeThePlayerOP
#
#
# Then, to see if the option is set, you can call is_option_enabled or get_option_value.
#####################################################################


# To add an option, use the before_options_defined hook below and something like this:
#   options["total_characters_to_win_with"] = TotalCharactersToWinWith
#
class MacguffinsNeeded(Range):
    """Only used when Goal Type is Full Clear Charts. How many Full Clear Charts you have to collect before your goal song unlocks.
    If this is higher than Full Clear Charts In Pool, it is lowered to match the pool."""
    display_name = "Full Clear Charts Needed"
    range_start = 1
    range_end = MAX_MACGUFFINS
    default = 25

class SongAmount(Range):
    """The amount of songs in your world. Does not include Starting Songs and the Goal Song."""
    display_name = "Total Songs"
    range_start = 5
    range_end = 319
    #Range_End is the size of the full song list (319). If the list grows, raise it. Asking for more songs than
    #are available (for example with Epic Games Songs off) just uses every song that is left.
    default = 75

class MacguffinPool(Range):
    """Only used when Goal Type is Full Clear Charts. How many Full Clear Charts are placed in the multiworld for you (max 250).
    If your world doesn't have enough free locations for this many, the amount is lowered to fit."""
    display_name = "Full Clear Charts In Pool"
    range_start = 1
    range_end = MAX_MACGUFFINS
    default = 50

class DuplicateSong(Range):
    """Of the item slots left over after the Full Clear Charts, songs and instruments, the percent that become extra copies of songs
    instead of filler/trap items."""
    display_name = "Duplicate Song Percentage"
    range_start = 0
    range_end = 100
    default = 10

class StartingSongs(Range):
    """The amount of songs you start with."""
    display_name = "Start Amount"
    range_start = 1
    range_end = 12
    default = 4

class ForceSong(OptionList):
    """Guarantees the song(s) specifed will be generated in the multiworld, even if Epic Games Songs is off. Song name must be identical to the one in the list of songs."""
    display_name = "Force Songs"
    verify_item_name = True

class RemoveSong(OptionList):
    """Removes the song(s) specifed will NOT be generated in the multiworld. Song name must be identical to the one in the list of songs."""
    display_name = "Remove Songs"
    verify_item_name = True

class GoalSong(OptionList):
    """Guarantees one of the songs specified will be your goal song, even if Epic Games Songs is off. Song name must be identical to the one in the list of songs."""
    display_name = "Force Goal"
    verify_item_name = True

class EpicGamesSongs(DefaultOnToggle):
    """Include the songs by Epic Games (the Festival originals, remixes and collabs) in your song pool.
    Turn this off to only play licensed songs.

    Force Songs and Force Goal override this: a song named there is still added even if it is an Epic Games song."""
    display_name = "Epic Games Songs"

class LocalFiller(Range):
    """What percentage of your filler items (the "500 V-Bucks") are forced to be in your own world instead of being able to
    show up in other players' worlds. Traps are not affected.

    The local ones are a separate item called "500 V-Bucks (Local)"."""
    display_name = "Local Filler Percentage"
    range_start = 1
    range_end = 99
    default = 50

class InstrumentSanity(Toggle):
    """Adds an extra "<Instrument> Clear" location for every song in your pool, for every instrument in Enabled Instruments.
    Each one requires the song itself plus that instrument's item (Drums, Lead, Bass, Vocals, Pro Drums, Pro Lead, Pro Bass or Pro Vocals).

    A song's normal "Song Clear" location then also needs every enabled instrument.

    You always start the game having randomly received one of your enabled instruments. If this option is off, none of the
    Instrument Sanity locations are generated, so the instrument items are classified as Useful instead of progression."""
    display_name = "Instrument Sanity"
    default = False

class EnabledInstruments(OptionSet):
    """The instruments you are willing to play. Instruments that are not listed get no Instrument Sanity locations,
    their items are removed from your item pool, and Song Clear locations don't require them.
    You will never start with an instrument that isn't listed."""
    display_name = "Enabled Instruments"
    valid_keys = frozenset(INSTRUMENT_KEYS)
    default = frozenset(INSTRUMENT_KEYS)

class GoalType(Choice):
    """What unlocks your goal song.
    Full Clear Charts: collect enough Full Clear Chart items (see Full Clear Charts In Pool and Full Clear Charts Needed).
    Song Clears: clear enough songs. Every song's Song Clear location gives you a Song Clear item, and you need
    "Song Clears Needed" percent of them. No Full Clear Charts are added to your item pool in this mode."""
    display_name = "Goal Type"
    option_full_clear_charts = GOAL_FULL_CLEAR_CHARTS
    option_song_clears = GOAL_SONG_CLEARS
    default = GOAL_FULL_CLEAR_CHARTS

class SongClearsNeeded(Range):
    """Only used when Goal Type is Song Clears. The percentage of the songs in your world (not counting the goal song)
    you have to clear before the goal song unlocks."""
    display_name = "Song Clears Needed"
    range_start = 1
    range_end = 100
    default = 50

# This is called before any manual options are defined, in case you want to define your own with a clean slate or let Manual define over them
def before_options_defined(options: dict[str, Type[Option[Any]]]) -> dict[str, Type[Option[Any]]]:
    options["song_total"] = SongAmount
    options["duplicate_songs"] = DuplicateSong
    options["macguffin_pool"] = MacguffinPool
    options["macguffins_needed"] = MacguffinsNeeded
    options["epic_games_songs"] = EpicGamesSongs
    options["local_filler"] = LocalFiller
    options["start_total"] = StartingSongs
    options["force_song"] = ForceSong
    options["remove_song"] = RemoveSong
    options["force_goal"] = GoalSong
    options["instrument_sanity"] = InstrumentSanity
    options["enabled_instruments"] = EnabledInstruments
    options["goal_type"] = GoalType
    options["song_clears_needed"] = SongClearsNeeded
    return options


# This is called after any manual options are defined, in case you want to see what options are defined or want to modify the defined options
def after_options_defined(options: Type[PerGameCommonOptions]):
    # To access a modifiable version of options check the dict in options.type_hints
    # For example if you want to change DLC_enabled's display name you would do:
    # options.type_hints["DLC_enabled"].display_name = "New Display Name"

    #  Here's an example on how to add your aliases to the generated goal
    # options.type_hints['goal'].aliases.update({"example": 0, "second_alias": 1})
    # options.type_hints['goal'].options.update({"example": 0, "second_alias": 1})  #for an alias to be valid it must also be in options

    pass

# Use this Hook if you want to add your Option to an Option group (existing or not)
def before_option_groups_created(groups: dict[str, list[Type[Option[Any]]]]) -> dict[str, list[Type[Option[Any]]]]:
    # Uses the format groups['GroupName'] = [TotalCharactersToWinWith]
    groups["Songs"] = [SongAmount, StartingSongs, DuplicateSong, EpicGamesSongs, ForceSong, RemoveSong]
    groups["Goal"] = [GoalType, GoalSong, MacguffinPool, MacguffinsNeeded, SongClearsNeeded]
    groups["Instruments"] = [InstrumentSanity, EnabledInstruments]
    groups["Filler"] = [LocalFiller]
    return groups

def after_option_groups_created(groups: list[OptionGroup]) -> list[OptionGroup]:
    return groups
