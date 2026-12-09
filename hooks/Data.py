from .Festival import INSTRUMENTS, EXTRA_ITEMS

# called after the game.json file has been loaded
def after_load_game_file(game_table: dict) -> dict:
    return game_table

# called after the items.json file has been loaded, before any item loading or processing has occurred
# if you need access to the items after processing to add ids, etc., you should use the hooks in World.py
def after_load_item_file(item_table: list) -> list:
    # The instrument items and the Song Clear item are defined in hooks/Festival.py instead of items.json,
    # so rerunning !JSONGenerator.py (which rewrites items.json) can't wipe them out.
    present = {item["name"] for item in item_table}
    for item in EXTRA_ITEMS:
        if item["name"] not in present:
            item_table.append(dict(item))
    return item_table

# NOTE: Progressive items are not currently supported in Manual. Once they are,
#       this hook will provide the ability to meaningfully change those.
def after_load_progressive_item_file(progressive_item_table: list) -> list:
    return progressive_item_table

# called after the locations.json file has been loaded, before any location loading or processing has occurred
# if you need access to the locations after processing to add ids, etc., you should use the hooks in World.py
def after_load_location_file(location_table: list) -> list:
    # Instrument Sanity locations are generated here for every song, from the INSTRUMENTS list in hooks/Festival.py.
    # They are appended after every normal location (same order the old instrument_locations.json used).
    # Which of them actually exist for a player is decided in hooks/Helpers.py (before_is_location_enabled).
    suffix = " - Song Start"
    instrument_locations = []
    for location in location_table:
        name = location["name"]
        if not name.endswith(suffix):
            continue
        song = name[:-len(suffix)]
        song_categories = location.get("category", [])        # e.g. ["(Song List)", "B"]
        for instrument in INSTRUMENTS:
            requires = f"|{song}|" + "".join(f" AND |{item}|" for item in instrument["items"])
            instrument_locations.append({
                "name": f"{song} - {instrument['key']} Clear",
                "category": song_categories[:1] + ["Instrument Sanity", instrument["key"]] + song_categories[1:],
                "requires": requires,
            })
    return location_table + instrument_locations

# called after the events.json file has been loaded, before any processing has occurred
# If you need access to the events after processing, you should use the hooks in World.py
def after_load_event_file(event_table: list) -> list:
    return event_table

# called after the regions.json file has been loaded, before any location loading or processing has occurred
# if you need access to the locations after processing to add ids, etc., you should use the hooks in World.py
def after_load_region_file(region_table: dict) -> dict:
    return region_table

# called after the categories.json file has been loaded
def after_load_category_file(category_table: dict) -> dict:
    return category_table

# called after the categories.json file has been loaded
def after_load_option_file(option_table: dict) -> dict:
    # option_table["core"] is the dictionary of modification of existing options
    # option_table["user"] is the dictionary of custom options
    return option_table

# called after the meta.json file has been loaded and just before the properties of the apworld are defined. You can use this hook to change what is displayed on the webhost
# for more info check https://github.com/ArchipelagoMW/Archipelago/blob/main/docs/world%20api.md#webworld-class
def after_load_meta_file(meta_table: dict) -> dict:
    return meta_table
