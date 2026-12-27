"""Says what each page sounds like, from where its picture is set.

  python3 tool/find_places.py  ->  assets/audio/places.json

Most pages have a line in tool/stages.txt with a place and an hour, and
that is enough. The pictures built by hand in tool/blender_art.py have an
hour if they are outdoors; the rooms are listed below. A page that is a
close-up of a thing is left out, and keeps the air of the page before.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent

ROOMS = {
    'inn': 'tavern', 'kitchen': 'fire', 'cottage': 'fire', 'workshop': 'fire', 'forge': 'fire', 'hall': 'hall', 'infirmary': 'hall',
    'chamber': 'stone', 'study': 'stone', 'library': 'stone', 'corridor': 'stone', 'chapel': 'stone', 'vault': 'stone', 'cell': 'stone',
    'belfry': 'wind', 'cellar': 'cave', 'cave': 'cave', 'mine': 'cave', 'barn': 'barn', 'stable': 'barn', 'warehouse': 'barn',
    'tent': 'camp', 'camp': 'camp', 'harbour': 'coast', 'shore': 'coast', 'boat': 'coast', 'river': 'river', 'ford': 'river',
    'marsh': 'marsh', 'battle': 'war', 'breath': 'void', 'snow': 'wind', 'ridge': 'wind', 'moor': 'wind', 'ruin': 'wind', 'memory': 'wind',
}
TOWN = {'street', 'market', 'square', 'courtyard'}

# The hand-built pictures: rooms, and the few outdoors that need saying.
BY_HAND = {
    'fire': 'dragon_tally_house eyes_harvest_morning eyes_war_letter origin_civilian_table origin_dwarf_forge love_mira_3 '
            'event1_collector_table event5_elowen event4_last_story home_royal home_royal_after interlude_salt_road_letters '
            'interlude_yeva_letter interlude_petra_letter event7_knock_opened event2_burning event2_fenn_falls',
    'tavern': 'event1_carrier_table event3_kitchen civilian_intro_15 epilogue_tidings epilogue_names royal_salt_road_tavern '
              'chronicle_settled_end eyes_harvest_feast rumour_salt_road',
    'hall': 'dragon_tally_count dragon_eve event5_claims event5_council event1_organized event8_barn event8_gathering event8_names '
            'event8_dragon_door event4_ward event2_hospital prologue_royal_intro',
    'stone': 'eyes_crown_night event5_precinct_back event5_king event5_king_maud event5_rolls event3_vault royal_last_vigil event3_rane '
             'event1_last_bell',
    'barn': 'dragon_ilse_ask dragon_quill event6_net_loft event6_long_net event4_hendrik_passing eyes_ships',
    'cave': 'dragon_old_forge dragon_truth',
    'camp': 'wanderer_intro_01 love_karr_2 event2_envoy prologue_roadside_camp harem_watch fire_rafe event2_march prologue_orc_intro '
            'wanderer_saoirse_prep_tactics wanderer_saoirse_camp_night love_orin_1 love_orin_4',
    'town': 'salt_road_yeva_market salt_road_departure wanderer_intro_05 wanderer_intro_06 civilian_intro_14 event5_unfelting event5_coda '
            'event1_settled event1_toll_trouble event1_coda road_crossroads harem_lanterns origin_demon_name event2_veteran',
    'war': 'event5_war_gallery event2_skirmish event1_barricade event1_uprising event1_crushed event6_raids event6_two_fires event6_beachhead '
           'event7_bridge dragon_night_raid',
    'coast': 'event6_strange_sails event6_evacuation event6_cairnwake event6_northwatch event6_parley event6_tide_turns event6_coda '
             'event6_settled eyes_ships_after corwin_fishing_village ending_reunion_earned',
    'river': 'corwin_river_crossing origin_orc_border event2_well_hour event2_treaty_ground home_civilian halla_first harem_vesper_meet '
             'prologue_demon_intro',
    'forest': 'origin_elf_boundary prologue_ruin_visit wanderer_intro_09 wanderer_tollkeeper_approach wanderer_tollkeeper_standoff',
    'birds': 'dragon_lowfold event8_survived event3_coda event7_survival_coda wanderer_intro_11 wanderer_intro_13',
    'wind': 'dragon_smoke dragon_climb dragon_tally_ridge dragon_burial dragon_reckoning dragon_end_bound dragon_wren_farewell event3_empty_ground '
            'event3_preacher event3_lodge event3_last_sweep event2_mara_grave event2_crown_victory event7_last_road event7_repelled '
            'event1_courier chapter1_harvest_time_passes chapter1_harvest_event civilian_return_home_01 civilian_return_fields '
            'civilian_return_convergence civilian_aldenmoor_joss_visit royal_birthright event5_mourning event5_war_after halla_second_board '
            'halla_second_terms halla_last_ally halla_last_bought halla_last_owed halla_last_open salt_road_petra_roof prologue_start',
    'void': 'herald_one_open herald_two_price herald_three herald_three_step event8_revealed event8_walk event8_shadow event8_chorus event7_door_held event7_first_knock',
    'marsh': 'event4_cough event4_market event4_pit event4_line event4_eve event4_settled event4_coda event4_contained eyes_plague',
}


def outdoors(name, kind, hour):
    """Birds by day and crickets by night, unless something is wrong there."""
    if name.startswith('event4'):
        return 'marsh'
    if name.startswith('event6'):
        return 'coast'
    # Nothing sings where the Legion has been, and nothing at all by the door.
    if name.startswith('event8'):
        return 'birds' if name.startswith('event8_ally') and hour in ('day', 'gold') else 'void'
    if name.startswith('event7'):
        return 'birds' if 'epilogue' in name else 'wind'
    if hour in ('raid', 'red'):
        return 'war' if hour == 'raid' else 'wind'
    if hour in ('night', 'dusk'):
        return 'night'
    if kind in TOWN:
        return 'town'
    if kind in ('forest', 'grove'):
        return 'forest'
    return 'birds' if hour in ('day', 'gold', 'predawn') else 'rain' if hour == 'rain_dusk' else 'wind'


def main():
    out = {}
    src = (ROOT / 'tool/blender_art.py').read_text()
    body = {m[1]: m[2] for m in re.finditer(r'^def (\w+)\(s[^)]*\):\n(.*?)(?=^def |^[A-Z]|\Z)', src, re.S | re.M)}
    for name, fn in re.findall(r"^    '(\w+)': (?:lambda s: )?(\w+)", src[src.index('\nSETS = {'):], re.M):
        hour = re.search(r"(?:countryside|wellside|land)\(s, '(\w+)'", body.get(fn, ''))
        if hour:
            out[name] = outdoors(name, '', hour[1])
    for line in (ROOT / 'tool/stages.txt').read_text().splitlines():
        if '|' not in line or line[0] == '#':
            continue
        name, place, hour = (c.strip() for c in line.split('|')[:3])
        kind = place.split()[0]
        if kind == 'still':
            continue
        air = ROOMS.get(kind) or outdoors(name, kind, hour)
        # The high open places by night still have crickets; snow has not.
        if kind in ('moor', 'ruin', 'ridge') and hour in ('night', 'dusk') and not name.startswith(('event7', 'event8')):
            air = 'night'
        out[name] = air
    for air, names in BY_HAND.items():
        for name in names.split():
            out[name] = air
    pages = {s['sceneId'] for f in (ROOT / 'assets/scenes').glob('*.json') for s in json.loads(f.read_text())}
    unknown = sorted(n for names in BY_HAND.values() for n in names.split() if n not in pages)
    assert not unknown, f'no such page: {unknown}'
    out = {k: v for k, v in sorted(out.items()) if k in pages}
    (ROOT / 'assets/audio/places.json').write_text(json.dumps(out, indent=0) + '\n')
    count = {}
    for v in out.values():
        count[v] = count.get(v, 0) + 1
    print(len(out), 'of', len(pages), dict(sorted(count.items(), key=lambda kv: -kv[1])))
    print('keep the air before:', sorted(pages - set(out)))


if __name__ == '__main__':
    main()
