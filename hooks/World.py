# Object classes from AP core, to represent an entire MultiWorld and this individual World that's part of it
from typing import Any
from worlds.AutoWorld import World
from BaseClasses import MultiWorld, CollectionState, Item, ItemClassification
from Options import OptionError

# Object classes from Manual -- extending AP core -- representing items and locations that are used in generation
from ..Items import ManualItem
from ..Locations import ManualLocation

# Raw JSON data from the Manual apworld, respectively:
#          data/game.json, data/items.json, data/locations.json, data/regions.json
#
from ..Data import game_table, item_table, location_table, region_table

# These helper methods allow you to determine if an option has been set, or what its value is, for any player in the multiworld
from ..Helpers import is_option_enabled, is_item_enabled, get_option_value, format_state_prog_items_key, ProgItemsCat, remove_specific_item

from .Festival import (INSTRUMENT_KEYS, ALL_INSTRUMENT_ITEMS, instrument_items_for, GOAL_SONG_ITEM, SONG_CLEAR_ITEM,
                       GOAL_EVENT_LOCATION, GOAL_FULL_CLEAR_CHARTS, GOAL_SONG_CLEARS, LOCAL_FILLER_ITEM)

# calling logging.info("message") anywhere below in this file will output the message to both console and log file
import logging
from math import floor, ceil

########################################################################################
## Order of method calls when the world generates:
##    1. create_regions - Creates regions and locations
##    2. create_items - Creates the item pool
##    3. set_rules - Creates rules for accessing regions and locations
##    4. generate_basic - Runs any post item pool options, like place item/category
##    5. pre_fill - Creates the victory location
##
## The create_item method is used by plando and start_inventory settings to create an item from an item name.
## The fill_slot_data method will be used to send data to the Manual client for later use, like deathlink.
########################################################################################



# Use this function to change the valid filler items to be created to replace item links or starting items.
# Default value is the `filler_item_name` from game.json
def hook_get_filler_item_name(world: World, multiworld: MultiWorld, player: int) -> list[str] | str | bool:
    return False

def before_generate_early(world: World, multiworld: MultiWorld, player: int) -> None:
    """
    This is the earliest hook called during generation, before anything else is done.
    Use it to check or modify incompatible options, or to set up variables for later use.
    """
    # Values worked out in before_create_items_starting and used later (set_rules / slot data).
    world.mrgrGoalSong = None
    world.mrgrSheetName = None
    world.mrgrSheetAmt = 0          # Full Clear Charts needed (full_clear_charts goal)
    world.mrgrSheetPool = 0         # Full Clear Charts actually placed in the pool
    world.mrgrClearsNeeded = 0      # Song Clears needed (song_clears goal)
    world.mrgrGoalType = get_option_value(multiworld, player, "goal_type")

    # The "(Local)" filler may only ever land in this player's own world. How many filler items get swapped
    # for it is decided in after_create_items.
    world.options.local_items.value.add(LOCAL_FILLER_ITEM)

    if is_option_enabled(multiworld, player, "instrument_sanity") and not get_option_value(multiworld, player, "enabled_instruments"):
        raise OptionError(f"{world.player_name}: Instrument Sanity is on but Enabled Instruments is empty. "
                          f"Pick at least one of: {', '.join(INSTRUMENT_KEYS)}.")

def before_create_regions(world: World, multiworld: MultiWorld, player: int):
    """
    Called before regions and locations are created. Not clear why you'd want this, but it's here.
    Victory location is included, but Victory event is not placed yet.
    """
    pass

def after_create_regions(world: World, multiworld: MultiWorld, player: int):
    """
    Called after regions and locations are created, in case you want to see or modify that information.
    Victory location is included.

    Use this hook to modify locations from the world
    If you wish to remove them entirely, use Helpers.before_is_location_enabled instead.
    """

    # Add your code here to calculate which locations to exclude
    for region in multiworld.regions:
        if region.player == player:
            for location in region.locations:
                # If you have other things you want to modify, you can do it here as well.
                # The fields you might care about are: item_rule, always_allow, progress_type, and show_in_spoiler.
                pass

# This hook allows you to access the item names & counts before the items are created. Use this to increase/decrease the amount of a specific item in the pool
# Valid item_config key/values:
# {"Item Name": 5} <- This will create qty 5 items using all the default settings
# {"Item Name": {"useful": 7}} <- This will create qty 7 items and force them to be classified as useful
# {"Item Name": {"progression": 2, "useful": 1}} <- This will create 3 items, with 2 classified as progression and 1 as useful
# {"Item Name": {0b0110: 5}} <- If you know the special flag for the item classes, you can also define non-standard options. This setup
#       will create 5 items that are the "useful trap" class
# {"Item Name": {ItemClassification.useful: 5}} <- You can also use the classification directly
def before_create_items_all(item_config: dict[str, int|dict], world: World, multiworld: MultiWorld, player: int) -> dict[str, int|dict]:
    return item_config

# The item pool before place_item(_category) are processed, in case you want to see the raw item pool at that stage
def before_create_items_place_items(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    return item_pool

# The item pool before starting items are processed, in case you want to see the raw item pool at that stage
def before_create_items_starting(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    # Universal Tracker bypass
    if hasattr(multiworld, "generation_is_fake") and hasattr(multiworld, "re_gen_passthrough"):
        if world.game in multiworld.re_gen_passthrough:
            slot_data = multiworld.re_gen_passthrough[world.game]
            world.mrgrGoalSong = slot_data["Goal Song"]
            world.mrgrSheetName = slot_data["Sheet Name"]
            world.mrgrSheetAmt = int(slot_data["Sheets Needed"])
            world.mrgrSheetPool = int(slot_data.get("Sheets In Pool", world.mrgrSheetAmt))
            world.mrgrGoalType = int(slot_data.get("Goal Type", GOAL_FULL_CLEAR_CHARTS))
            world.mrgrClearsNeeded = int(slot_data.get("Song Clears Needed", 0))
        return item_pool

    rng = world.random
    goalType = get_option_value(multiworld, player, "goal_type")
    sanity = is_option_enabled(multiworld, player, "instrument_sanity")
    enabledInstruments = [k for k in INSTRUMENT_KEYS if k in get_option_value(multiworld, player, "enabled_instruments")]
    song_rolled = get_option_value(multiworld, player, "song_total")
    startAmt = get_option_value(multiworld, player, "start_total")

    itemNamesToRemove = []
    locationNamesToRemove = []
    startingSongs = []
    songList = []
    traps = []
    sheetName = None

    def songLocationNames(song: str) -> list:
        # every location a song can own: Song Clear, Song Start and one per instrument
        return [song + " - Song Clear", song + " - Song Start"] + [f"{song} - {key} Clear" for key in INSTRUMENT_KEYS]

    # ---- sort the item table into songs, traps and the macguffin
    for item in item_table:
        category = item.get("category") or ["nuh-uh"]    # the generic filler has no category
        if category[0] == "(Songs)":
            if is_item_enabled(multiworld, player, item):
                songList.append(item["name"])
        elif category[0] == "(Traps)":
            traps.append(item["name"])
            itemNamesToRemove.append(item["name"])  # traps are re-added through adjust_filler_items
        elif category[0] != "(Goal Information Item)":
            if item.get("progression_skip_balancing"):  # the Full Clear Chart macguffin
                sheetName = item["name"]
    world.mrgrSheetName = sheetName

    # ---- remove any songs the player doesn't want
    for song in [] + get_option_value(multiworld, player, "remove_song"):
        if song in songList:
            songList.remove(song)
            itemNamesToRemove.append(song)
            locationNamesToRemove += songLocationNames(song)

    # ---- make sure the song count is possible (we need the starting songs, the goal song and the rolled songs)
    maxRolled = len(songList) - startAmt - 1
    if maxRolled < 1:
        raise OptionError(f"{world.player_name}: not enough songs left ({len(songList)}) for {startAmt} starting songs, a goal song and at least one more song.")
    if song_rolled > maxRolled:
        logging.info("Amount of songs is more than the world can handle! Setting it to the amount of songs available.")
        song_rolled = maxRolled

    rng.shuffle(songList)

    # ---- forced songs go near the front so they aren't trimmed away later
    for song in [] + get_option_value(multiworld, player, "force_song"):
        if song in songList:
            songList.remove(song)
            songList.insert(1 + startAmt, song)

    # ---- goal song. NOTE: the Goal Song info item is locked on its Song Clear location, so the player can
    #      start-hint "Goal Song" in their YAML to find out which song is their goal.
    forceGoals = [] + get_option_value(multiworld, player, "force_goal")
    forceGoals = [g for g in forceGoals if g in songList]
    if forceGoals:
        goalSong = rng.choice(forceGoals)
        songList.remove(goalSong)
    else:
        goalSong = songList.pop(0)
    world.mrgrGoalSong = goalSong
    itemNamesToRemove.append(goalSong)
    # The goal song is never unlocked by an item, so none of its other locations could ever be reached.
    locationNamesToRemove += [l for l in songLocationNames(goalSong) if l != goalSong + " - Song Clear"]

    goalLocation = multiworld.get_location(goalSong + " - Song Clear", player)
    goalItem = next(i for i in item_pool if i.name == GOAL_SONG_ITEM)
    goalLocation.place_locked_item(goalItem)
    item_pool.remove(goalItem)

    # ---- starting songs
    for _ in range(startAmt):
        startingSongs.append(songList.pop(0))

    for song in startingSongs:
        start_item = next(i for i in item_pool if i.name == song)
        multiworld.push_precollected(start_item)
        item_pool.remove(start_item)

    # ---- instruments. Disabled instruments never made it into the pool (hooks/Helpers.py before_is_item_enabled).
    #      Without Instrument Sanity there are no instrument locations to gate, so they're just Useful.
    if not sanity:
        for i in item_pool:
            if i.name in ALL_INSTRUMENT_ITEMS:
                i.classification = ItemClassification.useful

    # The player always starts with one random instrument from their enabled instruments. Lead is a matched
    # pair (guitar + keytar), so starting with Lead gives both.
    if enabledInstruments:
        startKey = rng.choice(enabledInstruments)
        for name in instrument_items_for([startKey]):
            start_item = next((i for i in item_pool if i.name == name), None)
            if start_item:
                multiworld.push_precollected(start_item)
                item_pool.remove(start_item)

    instrumentItemsInPool = len([i for i in item_pool if i.name in ALL_INSTRUMENT_ITEMS])

    # ---- trim down to the amount of songs that was rolled
    for song in songList[song_rolled:]:
        itemNamesToRemove.append(song)
        locationNamesToRemove += songLocationNames(song)
    songList = songList[:song_rolled]

    # ---- remove the items and locations we just decided against
    for itemName in itemNamesToRemove:
        for i in item_pool:
            if i.name == itemName:
                item_pool.remove(i)
                break

    namesToRemove = set(locationNamesToRemove)
    for region in multiworld.regions:
        if region.player == player:
            for location in list(region.locations):
                if location.name in namesToRemove:
                    region.locations.remove(location)
    if hasattr(multiworld, "clear_location_cache"):
        multiworld.clear_location_cache()

    # ================= GOAL: macguffins or song clears =================
    if goalType == GOAL_SONG_CLEARS:
        # No Full Clear Charts. Every remaining song's Song Clear location gives a locked Song Clear item instead.
        for i in item_pool:
            if i.name == sheetName:
                item_pool.remove(i)
                break
        clearLocations = [multiworld.get_location(song + " - Song Clear", player) for song in startingSongs + songList]
        for location in clearLocations:
            location.place_locked_item(world.create_item(SONG_CLEAR_ITEM))
        percent = get_option_value(multiworld, player, "song_clears_needed")
        world.mrgrClearsNeeded = min(len(clearLocations), max(1, ceil(len(clearLocations) * percent / 100)))
        world.mrgrSheetAmt = 0
    else:
        # Full Clear Charts: the player picks how many are in the pool (macguffin_pool) and how many are needed
        # (macguffins_needed). Both are capped by what the world can actually hold.
        unfilled = len(multiworld.get_unfilled_locations(player=player))
        freeSlots = unfilled - song_rolled - instrumentItemsInPool     # slots not taken by songs / instruments
        if freeSlots < 1:
            raise OptionError(f"{world.player_name}: there is no room for even one {sheetName}. "
                              f"Raise Total Songs or lower Full Clear Charts / instruments.")
        poolWanted = get_option_value(multiworld, player, "macguffin_pool")
        totalSheets = min(poolWanted, freeSlots)
        if totalSheets < poolWanted:
            logging.warning(f"{world.player_name}: only {freeSlots} free locations for {sheetName}s, so the pool was lowered from {poolWanted} to {totalSheets}.")
        neededWanted = get_option_value(multiworld, player, "macguffins_needed")
        world.mrgrSheetAmt = min(neededWanted, totalSheets)
        if world.mrgrSheetAmt < neededWanted:
            logging.warning(f"{world.player_name}: {neededWanted} {sheetName}s were needed but only {totalSheets} are in the pool, so {world.mrgrSheetAmt} are needed.")
        world.mrgrSheetPool = totalSheets

        for i in item_pool:                      # the one default chart; we re-add the exact amount below
            if i.name == sheetName:
                item_pool.remove(i)
                break
        for _ in range(totalSheets):
            item_pool.append(world.create_item(sheetName))

        # extra copies of songs replace a percentage of the slots that would otherwise be filler/traps
        spare = freeSlots - totalSheets
        if spare > 0 and songList:
            dupAmount = floor(spare * (get_option_value(multiworld, player, "duplicate_songs") / 100))
            for x in range(dupAmount):
                item_pool.append(world.create_item(songList[x % len(songList)]))

    item_pool = world.adjust_filler_items(item_pool, traps)
    return item_pool

# The item pool after starting items are processed but before filler is added, in case you want to see the raw item pool at that stage
def before_create_items_filler(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    # Use this hook to remove items from the item pool
    itemNamesToRemove: list[str] = [] # List of item names

    # Add your code here to calculate which items to remove.
    #
    # Because multiple copies of an item can exist, you need to add an item name
    # to the list multiple times if you want to remove multiple copies of it.

    for itemName in itemNamesToRemove:
        item = next(i for i in item_pool if i.name == itemName)
        remove_specific_item(item_pool, item)

    return item_pool

    # Some other useful hook options:

    ## Place an item at a specific location
    # location = next(l for l in multiworld.get_unfilled_locations(player=player) if l.name == "Location Name")
    # item_to_place = next(i for i in item_pool if i.name == "Item Name")
    # location.place_locked_item(item_to_place)
    # remove_specific_item(item_pool, item_to_place)

# The complete item pool prior to being set for generation is provided here, in case you want to make changes to it
def after_create_items(item_pool: list, world: World, multiworld: MultiWorld, player: int) -> list:
    # Local filler: swap local_filler percent of the normal filler for "500 V-Bucks (Local)", which is in this
    # player's local_items (set in before_generate_early) so it can only be placed in their own world.
    # Traps are left alone. At least one filler stays free to travel (and at least one is local) when there are 2+.
    if getattr(multiworld, "generation_is_fake", False):
        return item_pool
    fillerName = world.get_filler_item_name()
    fillerCount = len([i for i in item_pool if i.name == fillerName])
    if fillerCount:
        percent = get_option_value(multiworld, player, "local_filler")
        localCount = floor(fillerCount * percent / 100 + 0.5)
        if fillerCount >= 2:
            localCount = min(max(localCount, 1), fillerCount - 1)
        for _ in range(localCount):
            for i in item_pool:
                if i.name == fillerName:
                    item_pool.remove(i)
                    break
            item_pool.append(world.create_item(LOCAL_FILLER_ITEM))
    return item_pool

# Called before rules for accessing regions and locations are created. Not clear why you'd want this, but it's here.
def before_set_rules(world: World, multiworld: MultiWorld, player: int):
    pass

# Called after rules for accessing regions and locations are created, in case you want to see or modify that information.
def after_set_rules(world: World, multiworld: MultiWorld, player: int):
    # Use this hook to modify the access rules for a given location

    goalSong = world.mrgrGoalSong
    sheetName = world.mrgrSheetName
    goalType = world.mrgrGoalType

    # When Instrument Sanity is on, a song's "Song Clear" location should represent actually clearing every part,
    # so on top of owning the song it needs every ENABLED instrument's item(s). The goal song is skipped because
    # its Song Clear rule gets replaced by the Goal Amount check below.
    if is_option_enabled(multiworld, player, "instrument_sanity"):
        enabled = [k for k in INSTRUMENT_KEYS if k in get_option_value(multiworld, player, "enabled_instruments")]
        instrumentNames = instrument_items_for(enabled)
        for location in multiworld.get_locations(player):
            if location.name.endswith(" - Song Clear") and location.name != (goalSong + " - Song Clear"):
                old_rule = location.access_rule
                location.access_rule = (lambda state, old_rule=old_rule: old_rule(state)
                                        and all(state.has(instrument, player) for instrument in instrumentNames))

    # The goal song unlocks once "Goal Amount Reached" is true...
    goalLocation = multiworld.get_location(goalSong + " - Song Clear", player)
    goalLocation.access_rule = lambda state: state.has("Goal Amount Reached", player)

    # ...and Goal Amount Reached needs either enough Full Clear Charts or enough Song Clears.
    eventLocation = multiworld.get_location(GOAL_EVENT_LOCATION, player)
    if goalType == GOAL_SONG_CLEARS:
        clearsNeeded = int(world.mrgrClearsNeeded)
        eventLocation.access_rule = lambda state: state.has(SONG_CLEAR_ITEM, player, clearsNeeded)
    else:
        sheetAmt = int(world.mrgrSheetAmt)
        eventLocation.access_rule = lambda state: state.has(sheetName, player, sheetAmt)

    ## Common functions:
    # location = world.get_location(location_name, player)
    # location.access_rule = Example_Rule

    ## Combine rules:
    # old_rule = location.access_rule
    # location.access_rule = lambda state: old_rule(state) and Example_Rule(state)
    # OR
    # location.access_rule = lambda state: old_rule(state) or Example_Rule(state)

# The item name to create is provided before the item is created, in case you want to make changes to it
def before_create_item(item_name: str, world: World, multiworld: MultiWorld, player: int) -> str:
    return item_name

# The item that was created is provided after creation, in case you want to modify the item
def after_create_item(item: ManualItem, world: World, multiworld: MultiWorld, player: int) -> ManualItem:
    return item

# This method is run towards the end of pre-generation, before the place_item options have been handled and before AP generation occurs
def before_generate_basic(world: World, multiworld: MultiWorld, player: int):
    pass

# This method is run every time an item is added to the state, can be used to modify the value of an item.
# IMPORTANT! Any changes made in this hook must be cancelled/undone in after_remove_item
def after_collect_item(world: World, state: CollectionState, Changed: bool, item: Item):
    # the following let you add to the Potato Item Value count
    # if item.name == "Cooked Potato":
    #     state.prog_items[item.player][format_state_prog_items_key(ProgItemsCat.VALUE, "Potato")] += 1
    pass

# This method is run every time an item is removed from the state, can be used to modify the value of an item.
# IMPORTANT! Any changes made in this hook must be first done in after_collect_item
def after_remove_item(world: World, state: CollectionState, Changed: bool, item: Item):
    # the following let you undo the addition to the Potato Item Value count
    # if item.name == "Cooked Potato":
    #     state.prog_items[item.player][format_state_prog_items_key(ProgItemsCat.VALUE, "Potato")] -= 1
    pass


# This is called before slot data is set and provides an empty dict ({}), in case you want to modify it before Manual does
def before_fill_slot_data(slot_data: dict, world: World, multiworld: MultiWorld, player: int) -> dict:
    return slot_data

# This is called after slot data is set and provides the slot data at the time, in case you want to check and modify it after Manual is done with it
def after_fill_slot_data(slot_data: dict, world: World, multiworld: MultiWorld, player: int) -> dict:
    if world.mrgrGoalType == GOAL_SONG_CLEARS:
        goalText = f"(!{world.mrgrClearsNeeded} {SONG_CLEAR_ITEM}s to Unlock Goal!)"
    else:
        goalText = f"(!{world.mrgrSheetAmt} {world.mrgrSheetName}s to Unlock Goal!)"

    slot_data["visible_events"]["Goal Amount Reached"] = [goalText]
    slot_data["Goal Song"] = str(world.mrgrGoalSong)
    slot_data["Goal Type"] = int(world.mrgrGoalType)
    slot_data["Sheets Needed"] = str(world.mrgrSheetAmt)
    slot_data["Sheets In Pool"] = str(world.mrgrSheetPool)
    slot_data["Sheet Name"] = str(world.mrgrSheetName)
    slot_data["Song Clears Needed"] = int(world.mrgrClearsNeeded)
    # sets aren't JSON friendly
    slot_data["enabled_instruments"] = [k for k in INSTRUMENT_KEYS if k in get_option_value(multiworld, player, "enabled_instruments")]
    return slot_data

# This is called right at the end, in case you want to write stuff to the spoiler log
def before_write_spoiler(world: World, multiworld: MultiWorld, spoiler_handle) -> None:
    pass

# This is called when you want to add information to the hint text
def before_extend_hint_information(hint_data: dict[int, dict[int, str]], world: World, multiworld: MultiWorld, player: int) -> None:

    ### Example way to use this hook:
    # if player not in hint_data:
    #     hint_data.update({player: {}})
    # for location in multiworld.get_locations(player):
    #     if not location.address:
    #         continue
    #
    #     use this section to calculate the hint string
    #
    #     hint_data[player][location.address] = hint_string

    pass

def after_extend_hint_information(hint_data: dict[int, dict[int, str]], world: World, multiworld: MultiWorld, player: int) -> None:
    pass

def hook_interpret_slot_data(world: World, player: int, slot_data: dict[str, Any]) -> dict[str, Any]:
    """
        Called when Universal Tracker wants to perform a fake generation
        Use this if you want to use or modify the slot_data for passed into re_gen_passthrough
    """
    return slot_data
