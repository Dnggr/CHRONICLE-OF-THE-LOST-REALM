# Art prompts

One prompt per image. Generate with any image model (Microsoft Designer / Bing Image Creator, 
Gemini, ChatGPT, Leonardo). Paste the style line first, then the subject line.

Save each image as `art_in/<file name>.png` (jpg or webp also fine) in the project folder, then run
`python3 tool/import_art.py art_in`. The importer crops, shrinks to pixel size, cuts the palette and
writes the game files. Optional second frames: `<name>_blink.png` for a portrait with eyes closed,
`<name>_b.png` for a picture with lights dimmed.

Keep every heroine looking the same across images: reuse her exact subject line.

## Portrait style (paste before every portrait)

> high-quality anime pixel art portrait, 64x64 pixel sprite scaled up, crisp hard pixels, limited palette, clean dark outlines, cel shading, big expressive anime eyes with a white catch-light, head and shoulders bust, three-quarter view, dark dithered gradient background, dark fantasy RPG character, no text, no border

## Portraits — heroines first

- **`vesper`** — Sister Vesper Ashdown, 27-year-old woman, battle-nun of a burned sun temple: black nun's veil with a white forehead band, long straight black hair, pale skin, smoked amber-tinted round spectacles with glare stripes hiding her eyes, deadpan expression, white scapular with small black crosses over a dark habit, gold chain, one heavy iron gauntlet raised to adjust her glasses

- **`rhosyn`** — Rhosyn Vale, 24-year-old woman, hedge-witch fire-caller: crimson red bob haircut with a stray ahoge strand, bright red eyes, proud flustered pout with a faint blush, head tilted, white collared shirt with a dark tie, small embers floating around her

- **`mira`** — Mira Talbot, 26-year-old farm woman, the hero's childhood friend: messy chestnut hair in a ponytail, green eyes, freckles, wry warm smile, rolled sleeves, rust-red work dress with an apron, warm golden-hour light

- **`karr`** — Captain Isolde Karr, woman about forty, mercenary captain: black hair in a high ponytail, tan skin, a thin scar on one cheek, teasing confident smirk, chin raised, crimson and gold tabard over steel pauldrons

- **`corenna`** — Lady Corenna Marrow, 22-year-old noblewoman: very long straight black hair with blunt bangs, violet-blue eyes, pale skin, a thin gold circlet, earnest careful expression, purple court robe with gold trim

- **`aldous`** — Aldous: elderly, man, fair skin, grey short hair, short beard, stern expression, worn armour

- **`bettina`** — Bettina: adult, woman, warm skin, chestnut hair in a bun, stern expression, work clothes and an apron

- **`bram`** — Bram: adult, man, warm skin, brown short hair, short beard, calm expression, work clothes and an apron

- **`corwin`** — Corwin: adult, man, warm skin, brown short hair, stubble, sad, tired eyes, plain tunic

- **`dagna`** — Dagna: elderly, woman, tan skin, iron hair in a bun, stern expression, a travelling cloak

- **`elowen`** — Elowen: elderly, woman, pale skin, white hair in a bun, stern expression, a robe

- **`fen`** — Fen: elderly, man, tan skin, iron short hair, stubble, sad, tired eyes, plain tunic

- **`ferrick`** — Ferrick: elderly, man, warm skin, white hair with a heavy fringe, stubble, wry half-smile, plain tunic

- **`halvern`** — Halvern: adult, man, fair skin, iron short hair, stubble, stern expression, worn armour

- **`hendrik`** — Hendrik: elderly, man, tan skin, white hair with a heavy fringe, short beard, warm smile, work clothes and an apron

- **`herald_unbound`** — Herald Unbound: adult, man, ash skin, a deep hood, a blank pale mask with no features, faceless, plain tunic

- **`ilse`** — Ilse: elderly, woman, fair skin, straw hair in a bun, sad, tired eyes, plain tunic

- **`iska`** — Iska: adult, woman, brown skin, black hair tied back, stern expression, a travelling cloak

- **`joss`** — Joss: teenage, man, warm skin, brown short hair, stubble, sad, tired eyes, plain tunic

- **`king_aldric`** — King Aldric: elderly, man, pale skin, white a gold crown, long beard, sad, tired eyes, a fur-collared coat

- **`mara`** — Mara: elderly, woman, warm skin, grey hair in a bun, stern expression, plain tunic

- **`maren`** — Maren: elderly, woman, tan skin, grey long straight hair, stern expression, a travelling cloak

- **`nan`** — Nan: elderly, woman, fair skin, white hair in a bun, warm smile, plain tunic

- **`nella`** — Nella: adult, woman, fair skin, red hair in a bun, stern expression, work clothes and an apron

- **`once_ser_aldous`** — Once-Ser Aldous: elderly, man, ash skin, grey short hair, short beard, sad, tired eyes, worn armour

- **`orin`** — Orin: adult, man, brown skin, black short hair, stubble, calm expression, work clothes and an apron

- **`p_archer`** — player hero, archer: adult, woman, tan skin, black hair tied back, calm expression, a travelling cloak

- **`p_beast`** — player hero, beast: adult, man, tan skin, chestnut wild untamed hair, short beard, stern expression, a fur-collared coat

- **`p_demon`** — player hero, demon: adult, man, demon-blooded with red skin, small horns, glowing gold eyes, ink long straight hair, wry half-smile, a travelling cloak

- **`p_mage`** — player hero, mage: adult, woman, pale skin, white long straight hair, calm expression, a robe

- **`p_mystic`** — player hero, mystic: adult, woman, deep skin, ink hair in a bun, calm expression, a robe

- **`p_noble`** — player hero, noble: adult, woman, fair skin, blond long straight hair, calm expression, a robe

- **`p_orc`** — player hero, orc: adult, man, half-orc with green skin and small tusks, black hair tied back, stern expression, a fur-collared coat

- **`p_rogue`** — player hero, rogue: adult, man, brown skin, a deep hood, wry half-smile, plain tunic

- **`p_swordsman`** — player hero, swordsman: adult, man, warm skin, brown short hair, stubble, stern expression, worn armour

- **`p_wanderer`** — player hero, wanderer: adult, man, warm skin, chestnut hair tied back, freckles, warm smile, a travelling cloak

- **`petra`** — Petra: adult, woman, fair skin, blond hair in a bun, wry half-smile, a robe

- **`pip`** — Pip: teenage, man, fair skin, straw wild untamed hair, warm smile, plain tunic

- **`quill`** — Quill: adult, man, pale skin, brown hair with a heavy fringe, calm expression, a robe

- **`reyva`** — Reyva: adult, woman, deep skin, an open-faced helmet, sad, tired eyes, worn armour

- **`ruddock`** — Ruddock: adult, man, warm skin, red short hair, short beard, calm expression, worn armour

- **`saoirse`** — Saoirse: adult, woman, fair skin, red long straight hair, wry half-smile, a travelling cloak

- **`sorne`** — Sorne: adult, man, ash skin, a deep hood, calm expression, plain tunic

- **`standard_bearer`** — Standard-Bearer: teenage, man, ash skin, black short hair, sad, tired eyes, worn armour

- **`tamsin`** — Tamsin: teenage, woman, warm skin, red wild untamed hair, freckles, warm smile, plain tunic

- **`threska`** — Threska: adult, woman, pale skin, white a long braid, a scar on the cheek, stern expression, a fur-collared coat

- **`tilde`** — Tilde: teenage, woman, warm skin, brown a long braid, sad, tired eyes, plain tunic

- **`tobias`** — Tobias: adult, man, fair skin, blond short hair, wry half-smile, a robe

- **`tollkeeper`** — Tollkeeper: adult, man, tan skin, a deep hood, stubble, stern expression, plain tunic

- **`torvald`** — Torvald: adult, man, warm skin, blond wild untamed hair, long beard, warm smile, plain tunic

- **`tovin`** — Tovin: teenage, man, warm skin, chestnut wild untamed hair, freckles, warm smile, plain tunic

- **`wexler`** — Wexler: elderly, man, fair skin, white hair with a heavy fringe, calm expression, a robe

- **`wren`** — 16-year-old girl (a friend, not a romance): teenage, woman, fair skin, straw a long braid, freckles, calm expression, a travelling cloak

- **`yeva`** — Yeva: adult, woman, tan skin, brown a long braid, stern expression, a travelling cloak

- **`ysolde`** — Ysolde: elderly, woman, pale skin, black hair in a bun, stern expression, a robe

- **`yssa`** — Yssa: adult, woman, brown skin, a deep hood, calm expression, plain tunic

## Picture style (paste before every picture)

> detailed pixel art landscape, 16:9, crisp hard pixels, dithered sky gradient, painterly pixel clouds, limited moody palette, dark silhouetted foliage framing the foreground, glowing warm windows, atmospheric depth, dark fantasy RPG, no text, no characters in close-up

## Story pictures (wide, 16:9)

- **`prologue_ruin_visit`** — A forgotten temple door in deep forest, sun on the steps. golden sunset, pink and violet clouds.

- **`prologue_start`** — a great old leather book lying open on a stone plinth on a hilltop, pages glowing faintly, moonlit night, teal-green sky, full pale moon, stars.

- **`chapter1_harvest_intro`** — a wide wheat valley at harvest, a lone farmhouse and stooks of grain, a small cloaked traveller on the path, golden afternoon, lavender and pink clouds.

- **`event1_toll_trouble`** — a stone toll gate and guard tower across a muddy salt road, carts queued in the rain, a lantern in the tower window, overcast storm-grey sky.

- **`event2_envoy`** — a northern war camp of tents and banners in a mountain valley, campfires, an envoy riding in under a white flag, violet dusk with the last orange light.

- **`event3_empty_ground`** — the burnt shell of a great sun temple in a capital city, blackened columns and an empty courtyard, ash drifting, cold grey sky.

- **`dragon_smoke`** — a dark mountain ridge with smoke rising from a hidden valley, the silhouette of a huge dragon wheeling in a red ember sky.

- **`event4_cough`** — a lonely plague farmhouse in wet fields, shutters closed, one lit window, a cart by the gate, cold rain, grey-blue dusk.

- **`event5_kings_health`** — a gothic royal capital on a hill seen from below, spires and towers with lit windows, a huge pale moon behind it, dark trees framing the view.

- **`event6_strange_sails`** — a fishing harbour between two rocky headlands, strange dark-sailed warships on the horizon, villagers watching from the quay, bright afternoon.

- **`event7_omens`** — a sleeping village of crooked houses under a moonlit teal-green sky, one lit window, strange birds circling the moon.

- **`event8_revealed`** — a vast ancient stone door standing alone on a burnt plain, red light leaking from its cracks, ember sky.

- **`event8_survived`** — dawn over a quiet valley after the war, mist on the fields, the sun rising through pink and violet clouds.

- **`event7_survival_coda`** — a small rebuilt cottage at dawn, smoke from the chimney, a garden, pink and gold sky.

- **`road_crossroads`** — a crossroads inn at sunset with a well, a signpost and a covered wagon, a campfire, purple and pink clouds, green meadow.

- **`arena_road`** — an open dirt road through a meadow at sunset, pink and violet sky. Low empty ground across the bottom third, for two fighters to stand on.

- **`arena_wild`** — a dark pine forest clearing, moss and stones, dusky light. Low empty ground across the bottom third, for two fighters to stand on.

- **`arena_coast`** — a pale sand beach with rocks and a wrecked boat, grey sea, overcast sky. Low empty ground across the bottom third, for two fighters to stand on.

- **`arena_night`** — a moonlit field near dark pines, teal-green night sky, full moon. Low empty ground across the bottom third, for two fighters to stand on.

- **`prologue_village`** — The old marker where the Salt Road splits; the burnt shrine on its hill. golden sunset, pink and violet clouds.

- **`prologue_roadside_camp`** — Hendrik's fire under the awning of a shuttered smithy, in the rain. rainy blue dusk, wet reflections.

- **`chapter1_harvest_event`** — The empty granary and the quiet line outside it. overcast storm-grey sky, cold blue light.

- **`event1_barricade`** — Wagons chained across the Salt Road at night, and the ram coming. moonlit night, teal-green sky, full pale moon, stars.

- **`event2_march`** — Nine days north with the wagons, under the peaks of the Reach. overcast storm-grey sky, cold blue light.

- **`event2_burning`** — The high pinewoods alight along the whole of the north. sky lit red by fire, ember glow, smoke.

- **`event2_mara_grave`** — The burial trench at Aske farm; a wagon wheel for a headstone. overcast storm-grey sky, cold blue light.

- **`event3_vault`** — The Temple's oil vault: forty sealed jars the fire never reached. soft afternoon light, lavender and pink sky.

- **`dragon_lowfold`** — a sheep village of low stone walls and a squat bell tower under a high ridge, sheep in the fields, soft afternoon light.

- **`dragon_night_raid`** — She comes in low along the drove-way, and Lowfold burns. soft afternoon light, lavender and pink sky.

- **`dragon_climb`** — The top folds of Skell Ridge, a day above Lowfold. soft afternoon light, lavender and pink sky.

- **`dragon_truth`** — The casting-floor under the ridge: two cold eggs and a space. violet dusk, last orange light on the horizon.

- **`dragon_reckoning`** — At dusk she lands on the Tally tower, in plain sight. soft afternoon light, lavender and pink sky.

- **`event4_pit`** — The trench Fen cut in the field behind the churchyard. overcast storm-grey sky, cold blue light.

- **`event4_hendrik_passing`** — Hendrik on his pallet by the stable wall, and one lantern. moonlit night, teal-green sky, full pale moon, stars.

- **`event5_mourning`** — the royal capital in mourning at night, black banners on every tower, candles in windows, teal moonlit sky. The city in mourning, black banners.

- **`event6_beachhead`** — The harbour and its two horns: the night they land, the grey after. moonlit night, teal-green sky, full pale moon, stars.

- **`event6_tide_turns`** — The harbour and its two horns: the night they land, the grey after. moonlit night, teal-green sky, full pale moon, stars.

- **`event7_first_knock`** — From the inn window: a rushlight on a sill, and a small wet figure at the door. moonlit night, teal-green sky, full pale moon, stars.

- **`event7_bridge`** — The Tithe Bridge: the front rank comes on at a walk, twelve abreast. violet dusk, last orange light on the horizon.

- **`event8_barn`** — The tithe barn at Sallow Ford: a dozen small fires, and names said over and over. dark red last light, ash in the air.

- **`event8_walk`** — First light behind them: the last of the realm walks west with the Chronicle on a cart. dark red last light, ash in the air.

- **`event1_carrier_table`** — The Kirren way-house: one table for twenty, with thirty at it. overcast storm-grey sky, cold blue light.

- **`event1_uprising`** — First light on the Salt Road: three and two, tower after tower. overcast storm-grey sky, cold blue light.

- **`event3_preacher`** — a crowd gathered in the ash before the burnt sun temple, a preacher standing on rubble, grey sky, ash falling.

- **`event3_lodge`** — Bellik's lean-to against the last of the vestry wall. overcast storm-grey sky, cold blue light.

- **`event5_winter_garden`** — Lady Marrow's glass house: orange trees in painted tubs. soft afternoon light, lavender and pink sky.

- **`event5_claims`** — The Hall of Claims: banners from the hammerbeams, the floor all lawyers. moonlit night, teal-green sky, full pale moon, stars.

- **`wanderer_intro_07`** — A corner of the square, a small fire, and room made without asking. moonlit night, teal-green sky, full pale moon, stars.

- **`corwin_river_crossing`** — A river crossing: Corwin wading in, or the guards at the border ford. soft afternoon light, lavender and pink sky.

- **`corwin_bakery_found`** — A small, well-kept bakery, and a woman with flour to her elbows. golden sunset, pink and violet clouds.

- **`wanderer_tollkeeper_approach`** — The toll at the treeline: a rope across the road, and people who cannot leave. overcast storm-grey sky, cold blue light.

- **`civilian_intro_07`** — The road out of Aldenmoor; and the same road home, the fields gone yellow. violet dusk, last orange light on the horizon.

- **`civilian_return_home_01`** — The road out of Aldenmoor; and the same road home, the fields gone yellow. The fields have gone yellow and dead. violet dusk, last orange light on the horizon.

- **`royal_birthright`** — the royal capital under a storm, lightning over the spires, rain, a lone rider on the road below. A storm over the capital.

- **`royal_salt_road_tavern`** — The smallest tavern on the Salt Road, and a bar rubbed pale by elbows. violet dusk, last orange light on the horizon.

- **`royal_last_vigil`** — The palace chapel, the candles burned low; Aldous by the basin. violet dusk, last orange light on the horizon.

- **`origin_elf_boundary`** — The boundary grove: nine white stones, three of them lost to moss. violet dusk, last orange light on the horizon.

- **`origin_dwarf_forge`** — The liar's red: a hoop at heat in a dwarf's workshop. violet dusk, last orange light on the horizon.

- **`origin_orc_border`** — A river crossing: Corwin wading in, or the guards at the border ford. soft afternoon light, lavender and pink sky.

- **`origin_demon_name`** — A public fountain: crowds are safer than alleys. violet dusk, last orange light on the horizon.

- **`origin_civilian_table`** — The good bowl with the blue line: nobody says it is a farewell. golden sunset, pink and violet clouds.

- **`mira_return_home`** — Talbot farm: smoke from the chimney now, and laundry on a line. golden sunset, pink and violet clouds.

- **`salt_road_petra_roof`** — Petra on the customs-house roof, the market still dark below. cold pre-dawn, pale pink horizon.
