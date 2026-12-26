/// What comes back. Many choices were written down and never spoken of
/// again: you taught a child a song and that was the end of it. An echo is
/// owed to the hero who made the choice, and is paid at a crossroads later
/// on, by somebody who remembers (see GameController._echo).
class Echo {
  /// The world flag the choice sets, and the value it must set it to
  /// (null: any but false).
  final String flag;
  final Object? value;

  /// Told once, at the end of the crossroads page.
  final String text;

  /// Effects, like a choice's.
  final Map<String, dynamic> gives;

  /// Not told while this is false: the teller may have died since.
  final String? when;

  const Echo(this.flag, this.text,
      {this.value, this.gives = const {}, this.when});

  String get id => value == null ? flag : '$flag=$value';

  static Echo? byId(String id) => all.where((e) => e.id == id).firstOrNull;

  /// What a choice with these effects will bring back.
  static Iterable<Echo> of(Map<String, dynamic> effects) => all.where((e) {
        final set = effects['world_flags.${e.flag}'];
        return set != null && (e.value == null ? set != false : set == e.value);
      });

  static const all = [
    // ---- Small things on the way ----
    Echo(
        'denn_tie',
        'A runner goes by the crossroads so fast that the inn sign '
            'swings. He is forty yards on before he stops, and comes '
            'back.\n\n@Denn: It\'s you! Listen. I tell everyone about it. '
            'The tie. I tell them it was raining.\n\nHe is off again. Over '
            'his shoulder:\n\n@Denn: They all say, who\'d call that a tie? '
            'And I say, _exactly_.'),
    Echo(
        'farmer_told_rest',
        'The carter has a message for somebody who looks like you. It '
            'has come through four people, and he is anxious to get it '
            'right.\n\n@Carter: "One in three is lying empty. We are '
            'hungry. It has clover on it." Does that mean anything?\n\nYou '
            'ask him to say the last part again.',
        gives: {'reputation.commonfolk': 1}),
    Echo(
        'toll_receipt',
        'The clerk who sits at the inn table with the parish books asks '
            'if anyone has paper to light his pipe. You turn out your '
            'pockets, and there it is. _Received of a traveller, ten '
            'silver, for the use of a road._\n\nHe reads it. He reads the '
            'seal. He goes a slow, happy pink.\n\n@Clerk: He _signed_ it? '
            'He put his _name_ to it? Oh, may I have this? I\'ll give you '
            'twelve.\n\n+12 Silver',
        gives: {'gold': 12}),
    Echo(
        'toll_schoolmaster',
        'Somebody has been teaching the inn children sums. They are '
            'chalked all along the wall of the yard, in a very beautiful '
            'hand. _If a road costs ten silver, and nobody owns the road, '
            'how much is owed?_\n\nUnderneath, in wobbling letters, a child '
            'has written the answer. It is a round, fat nothing. Beside it '
            'somebody has put a tick.'),
    Echo(
        'toll_track_marked',
        'A woman with a baby on her back and a goat on a string stops '
            'you at the well, because of your boots.\n\n@Woman: Was it you '
            'did the stones? Three in a row? The man at the ford said, look '
            'for boots like that.\n\nShe had four silver, she says, and the '
            'toll was ten. She does not say thank you. She makes you hold '
            'the baby, which is better.',
        gives: {'reputation.commonfolk': 1}),
    Echo(
        'crooked_fence',
        'The carter is telling them about a fence, up the '
            'valley.\n\n@Carter: Leans like a drunk! And in the big wind, '
            'every fence on that lane went down but the one. She won\'t '
            'have it straightened. She says it\'s _listening_.\n\nYou drink '
            'your ale and say nothing whatever.'),
    Echo(
        'miller_taught',
        'There is a new sign on the notice post. MILLS MENDED. WHEELS, '
            'WEDGES, ANYTHING. ASK FOR THE MILLER.\n\nSomebody has asked '
            'the innkeeper about it. He was a miller for thirty years, she '
            'says, and never touched the works. Now nobody can get him to '
            'come home.',
        gives: {'reputation.commonfolk': 1}),
    Echo(
        'elsa_description',
        'You ask your one person for the day. You have got into the way '
            'of it. Brown hair, about this tall.\n\nThe old woman does not '
            'know her. But she takes the paper, and looks at the small '
            'square letters, and has you copy it out for her.\n\n@Old '
            'Woman: I\'ll ask one too, then. A day. Where\'s the '
            'harm?\n\nThat is two of you. You do the sum on the way to the '
            'pump.',
        gives: {'npc.corwin_ashe.trust': 1}),
    Echo(
        'altar_coin',
        'The pedlars have a new story. There is an altar on the hill '
            'road, they say, with money under a pebble, and if you are '
            'short you take one, and if you are not you leave one. Nobody '
            'knows who began it.\n\n@Drover: There was nine in it, when I '
            'went by. _Nine_. And not a soul about.\n\nHe shakes his head '
            'over it. He left one himself. He seems to be hoping somebody '
            'will explain it to him.',
        gives: {'reputation.commonfolk': 1}),
    // ---- Where the hero came from ----
    Echo(
        'elf_blighthistory',
        'A heron-feather is stuck in the well-post, and under it a note in '
            'your own people\'s script. You know the hand.\n\n'
            '_You asked what we were withholding. I put your question to the '
            'council, aloud, with the doors open. Nobody could look at me. '
            'It is the best question we have been asked in a hundred years. '
            'Eat something. Sael._'),
    Echo(
        'elf_refused_pear',
        'A boy off a reed-barge hands you a pear wrapped in leaves. An elf '
            'woman paid him to carry it, he says, and to say it right.\n\n'
            '@Boy: "You would not share it, so have all of it. You were '
            'right to be angry. I was angry at the wrong one." That\'s it. '
            'She made me say it four times.\n\n'
            'It is a very good pear.\n\n+5 Health',
        gives: {'health': 5}),
    Echo(
        'elf_warning_song',
        'Two small girls are skipping by the well, and it takes you a verse '
            'to hear what they are skipping to. It is the old warning-song. '
            'They have the second line wrong, and have added a duck.\n\n'
            '@Girl: Everyone knows it. My cousin had it from a boy who had a '
            'boat. You don\'t drink when the river tastes of pennies. That\'s '
            'what it\'s _for_.\n\n'
            'You gave that song to one child. You sit down on the edge of '
            'the well for a moment.'),
    Echo(
        'elf_carries_boat',
        'The paper boat is still in your pack. It has gone soft at the '
            'folds. You take it out to look at it, and a carter bound for '
            'the Capital sees you looking.\n\n'
            '@Carter: Is it for somebody?\n\n'
            'You tell him who. He does not laugh. He clears a place for it '
            'on the seat beside him, out of the wind.\n\n'
            '@Carter: I\'ve a daughter. I\'ll put it in the river by the '
            'palace steps myself. It\'ll get there.'),
    Echo(
        'elf_asked_sael',
        'There is a bow leaning on the notice post, and an old elf woman '
            'beside it, eating a pear with a bone knife.\n\n'
            '@Sael: Don\'t make a face. I have not come to help. I have come '
            'to see whether it was foolish of me to say no.\n\n'
            'She sits with you until the light goes. You talk about birds. '
            'In the morning there is only the pear core, and a new '
            'bowstring, waxed.'),
    Echo(
        'vampire_tomas_button',
        'A woman at the well turns round, and it is Sella, from the inn. She '
            'does not ask what you are. She never did.\n\n'
            '@Sella: He came up the lane at supper with that button in his '
            'fist. He ate three bowls. It _was_ burnt. He said it was the '
            'best thing he ever had in his mouth.\n\n'
            'She holds out her hand to shake yours. It has been a long time '
            'since anybody warm did that on purpose.'),
    Echo(
        'vampire_carried_tomas',
        'A lad is showing off to two carters. He was carried four miles '
            'once, he says, in the rain, by someone who never got tired and '
            'never once breathed in.\n\n'
            '@Tomas: Shaking, they were. The whole way. I thought it was the '
            'cold.\n\n'
            'Then he sees you. He goes quite still. Then he lifts his hat.\n\n'
            '@Tomas: It wasn\'t the cold, was it. Thank you.'),
    Echo(
        'mercenary_granary_warned',
        'A broad woman with flour on both sleeves is selling bread off a '
            'handcart. She looks at you twice, and then puts two loaves in '
            'your arms.\n\n'
            '@Baker: They came. The week after. Nineteen of them. We had the '
            'children in and the bell rung before the first one got a leg '
            'over the fence, and they looked at us, and went home.\n\n'
            'She will not take money. She looks offended that you tried.'
            '\n\n+5 Health',
        gives: {'health': 5}),
    Echo(
        'mercenary_followed_watchers',
        'A man in a good grey cloak sits down across the fire from you. He '
            'puts his hands where you can see them. He was one of the ones '
            'who counted that granary.\n\n'
            '@Scout: You followed me two miles and never put a bolt in me. I '
            'kept thinking about that. I\'ve left them. I drive geese '
            'now.\n\n'
            'There are, in fact, some geese.'),
    Echo(
        'mercenary_taught_guard',
        'A young guard on leave is drinking with his friends on the grass. '
            'He sees you and gets up so fast that he spills it.\n\n'
            '@Guard: It\'s them! That\'s who showed me. Finger _outside_, '
            'until you mean it. A lad ran out at me in the dark last month. '
            'He was nine. My finger was outside.\n\n'
            'He tries to say something else and cannot. You tell him you '
            'know.'),
    Echo(
        'mercenary_taught_gate',
        'Somebody has nailed a plank to the notice post, with a drawing on '
            'it: a gate, four stick men, and arrows. It is your gate drill. '
            'You showed it to one town, for one night.\n\n'
            'Under it, in six different hands, are the names of the villages '
            'that have copied it down.'),
    Echo(
        'dwarf_tunnel_marked',
        'A dwarf courier with a cold finds you at the well, and gives you a '
            'letter from the tunnel watch. It is one line long, as their '
            'letters are.\n\n'
            '_Found your mark. Found the crack. Eleven on that shift, all at '
            'supper. We have left your mark where it is._'),
    Echo(
        'dwarf_saw_crack',
        'A dwarf courier with a cold finds you at the well, and gives you a '
            'small iron wedge.\n\n'
            '@Courier: Off the prop you set. They had to change it for a '
            'proper one, and then nobody liked to throw it out. The lads say '
            'it held nine days. They say touch it for luck, and hand it '
            'back.\n\n'
            'You touch it. You hand it back.'),
    Echo(
        'orc_border_witness',
        'An ox-wagon stands on the grass with an open hand painted on the '
            'side. The old woman on the seat calls you by your name, and by '
            'your mother\'s.\n\n'
            '@Old Woman: That captain waves us through now. He says, "Is this '
            'one of _that_ one\'s?" You gave him your name to hold. He is '
            'still holding it. Here.\n\n'
            'It is a salt-cake. It would stop an arrow.\n\n+5 Health',
        gives: {'health': 5}),
    Echo(
        'orc_border_compromise',
        'An ox-wagon stands on the grass with an open hand painted on the '
            'side. The old woman on the seat looks down at you for some '
            'time.\n\n'
            '@Old Woman: Half got through. I cursed you for the other half '
            'all the way to the fields. Then they ate, and I stopped.\n\n'
            'She counts two silver into your hand. She has been carrying it '
            'for you.\n\n+2 Silver',
        gives: {'gold': 2}),
    Echo(
        'demon_broke_circle',
        'A thin young man with ink on his cuffs is reading the notice post. '
            'He turns, and drops everything he is holding. It is the '
            'apprentice from the circle.\n\n'
            '@Apprentice: I ran. You said run and I ran, I didn\'t even look '
            'back. I\'m a clerk now. I count turnips.\n\n'
            'He is crying, a little. He is also smiling.\n\n'
            '@Apprentice: I just really like the turnips.'),
    Echo(
        'demon_asked_warden',
        'A chapel rider reins in when he hears your name. Your chosen one. '
            'He has a message from the warden, and looks as though he wishes '
            'he had not read it.\n\n'
            '_You asked what I was afraid of, and I told you to go. My wife '
            'says that is not an answer. I was afraid of being wrong about '
            'you. I have decided to be, from now on. The gate is open._'),
    Echo(
        'demon_tied_knot',
        'A pedlar has a bundle of thread on her tray. She sells it to people '
            'going by the shrine, she says. There is a story about it '
            'now.\n\n'
            '@Pedlar: They say one of _those_ stopped there in the rain. '
            'Horns and all. And tied a knot for somebody. So folk think, '
            'well. If that one can be sorry for a person. You\'ve never seen '
            'so many knots.'),
    Echo(
        'civilian_debt_names',
        'A miller\'s cart pulls up. It is Joren, from home, with a paper on '
            'the seat beside him under a stone.\n\n'
            '@Joren: Your list. It went round. Somebody read it out in the '
            'grain office, name by name, and there was a clerk in there who '
            'was born on the ninth farm. Three ribbons are down. _Three._ '
            'Don\'t look at me like that, I\'ve got flour in my eye.'),
    Echo(
        'civilian_paid_ribbon',
        'A girl of about twelve walks up to you with her chin out, and '
            'counts coins into your hand. Her lips move.\n\n'
            '@Girl: Mam says we don\'t owe the Crown and we don\'t owe you. '
            'And she says she lit a candle. And she says you\'re to wear a '
            'scarf.\n\n+3 Silver',
        gives: {'gold': 3}),
    Echo(
        'civilian_promised_return',
        'There is a parcel for you behind the bar of the hedge-inn. It has '
            'been handed along the road for a week, inn to inn. Inside is a '
            'pair of socks, and a note in your father\'s hand. He hates '
            'writing.\n\n'
            '_You promised us all at the table. I believed you. Your '
            'mother says I am to tell you I am proud. I was going to. She '
            'did not need to say._'),

    // ---- The first road ----
    Echo(
        'prologue_cutpurse',
        'A boy steps out from behind the pedlar\'s cart. He is wearing '
            'shoes. It takes you a moment, because of the shoes.\n\n'
            '@Boy: You gave me half. I went back and forth on it for days. '
            'Nobody gives you _half_. So I bought a tray, and I sell pins. '
            'Here. That\'s your half of the pins.\n\n+4 Silver',
        value: 'shared',
        gives: {'gold': 4}),
    Echo(
        'prologue_cutpurse',
        'You put your hand to your purse in the crowd by the well, and there '
            'is another hand already there. You both look at it. It is the '
            'same boy.\n\n'
            '@Boy: Oh, no. Not _you_ again.\n\n'
            'He lets go. He looks thinner than he did. You could have '
            'done something about that, the first time, and both of you '
            'know it. You buy him a pie.\n\n-1 Silver',
        value: 'kept',
        gives: {'gold': -1}),
    Echo(
        'yeva_orphanage_secret',
        'A girl with a slate is doing sums on the inn step. She has a Salt '
            'Road accent and a new coat.\n\n'
            '@Nella: Yeva says somebody knew about us and never told. She '
            'says that\'s the most anybody ever gave her. I said, but they '
            'gave you _nothing_. And she said, yes, exactly.\n\n'
            'She frowns at the slate.\n\n@Nella: Is it a riddle?'),
    Echo(
        'yeva_orphanage_public',
        'Two guildsmen are arguing at the well about an orphan house on the '
            'Salt Road. One says the guild should pay for it. The other says '
            'the guild should have its name over the door.\n\n'
            'You remember Yeva at the gate, saying you had never watched a '
            'good thing become a banner. You are watching it now. The '
            'children will eat, though. You hold on to that. The children '
            'will eat.'),
    Echo(
        'tamsin_truth_promise',
        'A bell-ringer you never met is telling the carters about the Salt '
            'Road. She stops in the middle.\n\n'
            '@Ringer: No. That\'s not how it went. It\'s better my way, but '
            'it\'s not how it went. Tamsin\'d know. She\'s got us all doing '
            'it now, telling it straight. It\'s ruined my best three '
            'stories.\n\n'
            'She tells it again, properly. It is quieter. Everyone leans '
            'in.'),
    Echo(
        'tollkeeper_redeemed_path',
        'A Salt Road guild cart is stopped by the well, and the clerk on the '
            'seat is adding up a column with great joy. You last saw him '
            'with a knife in his hand.\n\n'
            '@Tollkeeper: Two years\' ledgers. Wrong from the first page! I '
            'found eleven silver in the _binding_. They clapped. Nobody ever '
            'clapped at me.\n\n'
            'He looks at you, and stops being funny.\n\n'
            '@Tollkeeper: I count them, too. The ones I held. Every morning. '
            'I thought you\'d want to know that I do.',
        value: 'guild'),
    Echo(
        'tollkeeper_redeemed_path',
        'A sailor has a letter for you, eight weeks old and wet through. You '
            'can read one line of it.\n\n'
            '_Nobody here knows what I did. I told them anyway. They gave me '
            'the nets to mend._',
        value: 'far_away'),

    // ---- The great troubles ----
    Echo(
        'event1_helped_ram',
        'A carter\'s wife stops you with a hand on your chest. She has a '
            'small girl on her hip, and the girl has a turnip.\n\n'
            '@Carter\'s Wife: You were on the rope. At the gate. She was up on '
            'the wagon when it started to go, and somebody got her down.\n\n'
            'The girl thinks about it. Then she gives you the turnip.\n\n'
            '+5 Health',
        gives: {'health': 5}),
    Echo(
        'war_helped_hob',
        'There is a wagon on the grass with a wheel off, and a man under it '
            'swearing. You know the swearing.\n\n'
            '@Hob: Look at that. It\'s the one who got wet. Hold this. No, '
            '_that_.\n\n'
            'You hold it. It takes an hour. He pays you in soup, and tells '
            'you every single thing that is wrong with the axle.\n\n'
            '+5 Health',
        gives: {'health': 5}),
    Echo(
        'war_deserter_saved',
        'A cooper is setting up at the edge of the grass. He limps, and then '
            'he forgets to limp. He sees you see it.\n\n'
            '@Cooper: I still do it when I\'m nervous. My wife thinks it was '
            'the war. I suppose it was.\n\n'
            'He has a baby asleep in a half-barrel, on the shavings. He '
            'does not say anything about it. He only turns the barrel, so '
            'that you can see.'),
    Echo(
        'war_deserter_reassigned',
        'A big man with a cooper\'s hands is carrying an old woman across the '
            'mud to the inn, because she asked him to. He sets her down as '
            'if she were eggs.\n\n'
            '@Jory: Ninety-one. I carried ninety-one, up there. I dropped '
            'none. The captain wrote it on a paper for me.\n\n'
            'He takes it out to show you. He has folded it so often that it '
            'is coming apart in four.'),
    Echo(
        'war_own_letter',
        'The hedge-inn has a letter for you. It is an answer. You had '
            'forgotten, almost, that you wrote one: the night before the '
            'battle, with a borrowed pen.\n\n'
            '_I got yours. I read it standing up. I had to go and stand in '
            'the yard. Come and see me when it is over. I do not mean that '
            'politely._'),
    Echo(
        'schism_dried_spoons',
        'A pilgrim is eating by the well, with a wooden spoon. When he is '
            'done he washes it, and dries it, and hands it to a stranger '
            'with an empty bowl.\n\n'
            '@Pilgrim: It\'s how they do it at the burnt kitchen. Both lots, '
            'now. Somebody just picked up a cloth one day and started '
            'drying, and didn\'t say which side they were on.\n\n'
            'You say it sounds like a sensible person.\n\n'
            '@Pilgrim: They say she was seven feet tall.'),
    Echo(
        'schism_bellik_comforted',
        'An old man in a chapel coat sits down next to you without being '
            'asked. It is Bellik, a long way from his lodge.\n\n'
            '@Bellik: You said you believed me. I\'ve been thinking. I did '
            'my work right that night. I did. And nobody did it to us '
            'either. It was a fire. I can say that now. It was only a '
            'fire.\n\n'
            'He says it several more times. It seems to get lighter.'),
    Echo(
        'schism_confessed_sale',
        'There is a woman mending a spoon on the inn step. The bowl has been '
            'split and pinned, with a neat line of copper. She does not look '
            'up.\n\n'
            '@Ansa: You could have said nothing. I\'d never have known. I\'d '
            'have wondered till I died.\n\n'
            'She bites off the thread.\n\n'
            '@Ansa: I\'m still cross. I wanted you to have that _and_ the '
            'thanks.'),
    Echo(
        'plague_water_carried',
        'A woman at the well watches you draw, and then takes the bucket out '
            'of your hands.\n\n'
            '@Woman: Thirty-one trips. Fen told the whole ward. You '
            'carried for us till dark. Sit. _Sit_, I said.\n\n'
            'She fills your bottle, your bowl and, when you are not looking, '
            'your boots, which she has decided need a wash.'),
    Echo(
        'plague_fen_fare_paid',
        'A boy waves at you from the top of a hay cart, with both arms. It is '
            'Fen. His mother and his two sisters are up there with him, and one '
            'of them has him by the belt, as if he might blow away.\n\n'
            '@Fen: Mum! Mum, that\'s _them_! That\'s the five silver!\n\n'
            'The cart does not stop. He keeps on waving until it is over the '
            'hill, and so do you.'),
    Echo(
        'plague_tob_friend',
        'Someone has left a teapot on the wall by the well, with a slate '
            'propped against it. The letters are a child\'s, and very '
            'careful.\n\n'
            '_TEA. ANYBODY. When you are tired let someone else pour. Tob '
            'says._\n\n'
            'It is still warm.\n\n+5 Health',
        gives: {'health': 5}),
    Echo(
        'plague_wheel_taught',
        'A cart goes by with one spoke paler than the rest. Dry oak, cut to '
            'a wedge. Not a nail in it. A nail is a lie you tell a '
            'wheel.\n\n'
            'It is not Dorrie\'s cart. You have never seen this one before. '
            'You taught it to her, and she must have taught it to somebody, '
            'and they to somebody else. You stand in the road and listen to '
            'it roll, quite true, all the way out of hearing.'),
    Echo(
        'plague_ansa_word',
        'An old woman is sitting on the well-kerb with a whetstone in her '
            'lap. She is not using it.\n\n'
            '@Ansa: You brought me what he said. I made out it was nothing. '
            '"She knows about the wheel." All those years, and that\'s what he '
            'sends.\n\n'
            'She turns the stone over.\n\n'
            '@Ansa: It was the right thing to send. I just wanted to tell '
            'somebody that it was the right thing.',
        when: "flags.hendrik_saved == false"),
    Echo(
        'mira_coop_saved',
        'A stranger pays for your supper at the hedge-inn, and points with '
            'her fork at a crate of seed on the bar. The stamp on it says '
            'TALBOT VALLEY CO-OPERATIVE.\n\n'
            '@Farmer: That was going under. Then twenty-five silver came down '
            'the road from nobody knows where. Forty families in it now. '
            'Mira won\'t say who it was. She just goes pink.'),
    Echo(
        'corwin_sister_resolution',
        'A baker\'s boy catches up with you, out of breath, holding a paper '
            'bag. He has run from the next village.\n\n'
            '@Boy: From the two of them. Him and his sister. She burnt the '
            'first lot because she was shouting at him. Then _he_ burnt the '
            'second lot because he was laughing.\n\n'
            'There are four buns in the bag. They are perfect.\n\n+5 Health',
        value: 'earned_reunion',
        gives: {'health': 5}),
    Echo(
        'corwin_sister_resolution',
        'Corwin is at the well. He does not see you. He is telling a carter '
            'about his sister, how she used to whistle through her teeth, '
            'and he says it all in the past.\n\n'
            'You know which street she lives on. You promised her. You stand '
            'behind the pedlar\'s cart until he has gone, holding a promise '
            'in each hand, and neither of them weighs less than the other.',
        value: 'privacy_protected'),
    Echo(
        'dragon_pip_story',
        'Somebody has carved a dog into the wood of the well-post. It is '
            'not good, but it is very much a dog. Under it, in small deep '
            'letters: _I DID HOLD ON. Pip._'),
    Echo(
        'dragon_wren_braced',
        'A shepherd girl is showing three smaller children how to stand. '
            'Back foot. Low hand. She has a crook, and they have sticks.\n\n'
            '@Wren: You don\'t push. You let the ground do it. Somebody showed '
            'me that when I was so scared I couldn\'t feel my feet.\n\n'
            'She has not seen you. You decide to leave it that way. She is '
            'doing it better than you did.',
        when: "npc.wren_calloway.status != 'dead'"),
    Echo(
        'dragon_held_hatchling',
        'Your pack is warm on one side. You look, and it is only the cloth '
            'you wrapped your hands in that day on the ridge, lying in the '
            'sun. It still smells of hot stone.\n\n'
            'You held a dragon once. It did not know where its tail ended. '
            'You find that you are smiling at a piece of cloth.'),
    Echo(
        'event5_glover_girl',
        'A Needle Row carrier has a packet for you. It is a pair of gloves, '
            'good ones, with no bill. There is a card.\n\n'
            '_You brought me his letter when you could have burned it. I had '
            'the left one cut already, for him. I made the right one to go '
            'with it. They ought to be worn._'),
    Echo(
        'event5_dagna_pension',
        'A crown rider asks the way to Lowfold. He has a heavy purse and a '
            'bad temper.\n\n'
            '@Rider: Thirty years\' back pay, for a warden with one arm. In '
            'the King\'s own writing, if you can call it that. It took me two '
            'days to find a clerk who\'d admit he could read it.\n\n'
            'You point him up the right road. You watch him go for longer '
            'than you need to.'),
    Echo(
        'invasion_rang_bell',
        'The hedge-inn has a little brass bell on the bar, and the man '
            'washing cups gives it one stroke, for no reason, at the turn of '
            'the afternoon.\n\n'
            '@Innkeeper: That\'s the tide. We\'re sixty miles from the sea, I '
            'know. A lad called Tibb came by and said someone ought to. He '
            'said you\'d know when it was yours to ring.'),
    Echo(
        'lantern_for',
        'It is getting dark. On the notice post, among the bounties and the '
            'lost dogs, somebody has hung a paper lantern. There is a list '
            'pinned beneath it, in a dozen different hands. All of it is '
            'names.\n\n'
            'You did that once, on one post, on one night. You did not think '
            'anyone was watching. You find the pencil on its string, and you '
            'add one.',
        value: 'the_dead'),
    Echo(
        'fenn_memory_honored',
        'An old sergeant is sitting to attention on the well-kerb, as some '
            'of them do.\n\n'
            '@Sergeant: I dreamed about Aldous Fenn. He was off duty. In '
            'thirty years I never saw that man off duty. He had his boots '
            'off. He looked at me as if to say, well, somebody told me I '
            'could.'),

    // ---- Added later: facts that had been noted and never used ----
    Echo(
        'dragon_cairn',
        'A shepherd is telling the potboy the way over the ridge, and '
            'drawing it in spilt ale.\n\n@Shepherd: Left at the cairn. '
            'There\'s a bell on top. You\'ll hear it before you see it, if '
            'there\'s wind.\n\nHe says that everyone who goes by puts a stone '
            'on. It is over his head now. He does not know who started it.',
        value: 'built',
        gives: {'reputation.commonfolk': 1}),
    Echo(
        'dragon_cairn',
        'There is a stone on the well-kerb with a bit of wool tied '
            'round it, and your name.\n\nWren has sent it, by three carters. '
            'There is no letter. There is only a smudged label.\n\n_This one '
            'went nearly as far as the first wall. I have been practising._',
        value: 'thrown',
        when: "npc.wren_calloway.status != 'dead'",
        gives: {'health': 6}),
    Echo(
        'dragon_cairn',
        'Somebody in the camp is singing a shearing song, the kind with '
            'forty verses, and singing it properly.\n\nYou heard it once in a '
            'voice that could not hold the tune. You had stood at a wall '
            'with your back turned, and waited.\n\nYou find that you know all '
            'the words. You find that you like the other version better.',
        value: 'alone',
        gives: {'health': 5}),
    Echo(
        'dragon_water_filled',
        'A thatcher at the next fire is complaining about '
            'Lowfold.\n\n@Thatcher: Half the north side never burned. I\'d '
            'counted on the north side. Somebody\'d gone and filled the '
            'butts.\n\nHe asks why you are smiling. Your shoulders, all at '
            'once, remember every bucket.',
        gives: {'reputation.commonfolk': 1}),
    Echo(
        'dragon_village_knows',
        'Two children by the well are playing at dragons. One of them '
            'roars. The other one puts up a hand.\n\n@Girl: No. Pip from '
            'Lowfold says that\'s wrong. He says you have to be _looking_ '
            'for something.\n\nThe first one thinks about it. Then she goes '
            'round the well again, very slowly, with her arms out, turning '
            'over stones.',
        gives: {'reputation.honor': 1}),
    Echo(
        'plague_garrick_word',
        'A lad with a spade over his shoulder stops to fill his bottle. '
            'He digs graves, he says. He is not ashamed of it.\n\n@Fen: Six '
            'foot. All of them, all through the worst. They said go '
            'shallow, and I said no, my da sent word.\n\nHe looks at you a '
            'second time.\n\n@Fen: It was you brought it. You sat down with '
            'him. He\'d been asking people all day.',
        gives: {'reputation.commonfolk': 2}),
    Echo(
        'plague_medicine_secured',
        'A man you do not know comes across the grass and holds out his '
            'left hand. The right one shakes.\n\n@Man: I was the ninth tin. '
            'She told me. She said there were twelve, and I was the '
            'ninth.\n\nHe does not seem to have planned what to say after '
            'that. He goes on shaking your hand.',
        gives: {'health': 8}),
    Echo(
        'plague_ruin_looted',
        'There is a new notice on the post, in a neat physician\'s hand. '
            '_Any person who bought lead, or a jar, from the carter of '
            'Factor Pryce: do not keep it in the house. Do not let children '
            'handle it._\n\nBelow, in another hand: _Too late for ours._\n\nYou '
            'read it twice. You had wondered, from time to time, where it '
            'had all gone.',
        gives: {'reputation.honor': -1}),
    Echo(
        'mira_estranged_letter_sent',
        'There is a letter for you at the hedge-inn. It has been there '
            'for some time.\n\nIt is three lines. The first is about the '
            'weather. The second says that somebody left the gate on the '
            'latch, and she has not got round to shutting it.\n\nThe third '
            'line has been crossed out. You hold it up to the light for a '
            'good while. It might be _come_. It might be only _cows_.',
        gives: {'npc.mira_talbot.trust': 1}),
    Echo(
        'schism_returned_silver',
        'A woman is eating soup by the wayside with great attention, as '
            'if somebody might ask her about it later.\n\n@Woman: It\'s from '
            'the temple kitchen. They send a cart now. It goes out as far '
            'as this. Somebody put thirty silver in the crock, all at once, '
            'and the cook sat down on the floor.\n\nShe holds out the bowl. '
            'It wants salt. It is the best thing that you have eaten for a '
            'month.',
        gives: {'health': 10}),
    Echo(
        'tollkeeper_watched_hostages',
        'An old woman sits down beside you on the kerb without asking, '
            'and pats your knee.\n\n@Old woman: I was looking at the trees on '
            'the left. I looked and I looked. I thought, if one person here '
            'has the sense to watch _me_.\n\nShe gives you an apple. She has '
            'polished it on her shawl.',
        gives: {'health': 5, 'reputation.commonfolk': 1}),
    Echo(
        'event5_felt_kept',
        'You feel in your pocket for a coin, and find a strip of black '
            'felt.\n\nA groom is watering horses at the trough. He sees it. '
            'He does not say anything. He opens his own coat, only a little '
            'way, and there is a strip like it, pinned on the inside.\n\nHe '
            'goes back to the horses. That is all. You are both a little '
            'less alone about it.',
        gives: {'health': 4}),
    Echo(
        'event5_maud_recorded',
        'A very small girl is being dragged past the crossroads by the '
            'hand.\n\n@Girl: Maud. MAUD. It\'s my name. It\'s a '
            'queen\'s.\n\n@Mother: She wasn\'t a queen, lovey.\n\n@Girl: She was '
            '_going_ to be. They wrote it down.\n\nThere have been four Mauds '
            'christened in this parish since the spring. For seventy years '
            'before that, there was not one.',
        gives: {'reputation.crown': 1}),
    Echo(
        'event5_stood_with_corenna',
        'A rider hands you a flat parcel, and does not wait for an '
            'answer. It holds one kid glove, for the left hand. The '
            'shoulder seam of something has been cut up to line it.\n\n_From '
            'the coat I wore that night,_ says the card. _I had thought it '
            'was the stone that held me up. I should like it known that I '
            'do know the difference. C. M._',
        gives: {'npc.corenna_marrow.trust': 1}),
    Echo(
        'corwin_still_searching',
        'There is a new sheet on the notice post, in a hand you know. '
            'It has been written out many times, and it has got '
            'shorter.\n\n_Elsa. If you are well, you need not write. If you '
            'are not, I am at the milestone inn, most winters. C._\n\nIt is a '
            'much better notice than the old one. You stand and look at it '
            'for longer than you can explain to the potboy.',
        gives: {'reputation.honor': 1}),
    Echo(
        'harvest_cause_known',
        'There is a field by the crossroads with nothing in it but '
            'clover. Somebody has put up a board.\n\n_NOT IDLE. RESTING. (Ask '
            'at the inn.)_\n\nYou ask at the inn. It turns out that a farmer '
            'told a farmer, who told them. It is all over the valley now. '
            'No one can say who had it first.',
        gives: {'reputation.commonfolk': 1}),
    Echo(
        'prologue_asked_stray',
        'There is a cat on the well-kerb, or something that has read '
            'about cats.\n\n@Stray: You asked what the other lines said. '
            'Hardly anyone does. They ask what _theirs_ will.\n\nIt washes '
            'one paw, for the look of the thing.\n\n@Stray: I went back and '
            'read yours. As far as it goes. I had to read it twice.\n\nWhen '
            'you look again there is only a wet place on the stone, and the '
            'wrong number of footprints.',
        gives: {'health': 5}),
    Echo(
        'mercenary_protected_granary',
        'A carter counts his sacks at the well, aloud, and gets to the '
            'end, and looks surprised.\n\n@Carter: All there. That\'s twice '
            'this month. There used to be a company worked this road. They '
            'say that somebody of theirs turned round and stood in front of '
            'a granary, and after that the rest hadn\'t the face for '
            'it.\n\nThe old badge is in your pocket. For once it does not '
            'weigh anything.',
        gives: {'reputation.commonfolk': 1}),
    Echo(
        'aldenmoor_sent_word_outcome',
        'A parcel has come from Aldenmoor. It has been a long time on '
            'the road. There is a pair of socks in it, and a drawing.\n\nThe '
            'drawing is of a house with four people outside. One of them is '
            'much taller than the door. Under it, Nessa has written: _I '
            'have left you in. So that you know there is a place._',
        gives: {'health': 8}),
    Echo(
        'aldenmoor_survived_without_you',
        'A pedlar has come through Aldenmoor. You ask, as if it did not '
            'matter much, how they are getting on.\n\n@Pedlar: Oh, grand. '
            'They\'ve a girl there who runs the whole place. Nessa '
            'something. She\'s a terror.\n\nHe scratches his ear.\n\n@Pedlar: '
            'She asked me the same about you. In just that voice.',
        gives: {'health': 6}),
    Echo(
        'war_hawk',
        'A woman in a grey shawl is asking everybody at the crossroads '
            'the same thing. She comes to you last.\n\n@Woman: Were you at '
            'the front? They said one blow. They said home for the sowing. '
            'I\'ve sown it myself. I only want to know when to start '
            'looking.\n\nYou had stood in a tent, and somebody had asked what '
            'you thought. You had said it as well.\n\nYou tell her what you '
            'know. She thanks you. It is very hard to be thanked.',
        gives: {'reputation.honor': 1}),
    Echo(
        'event1_saw_letters',
        'The clerk of the parish has a new rule, and he has nailed it '
            'over his desk. _EVERY LETTER WILL BE ANSWERED IN MORE THAN TWO '
            'LINES._\n\n@Clerk: It came down from the gate. Some bailiff had '
            'been keeping his replies. He laid them out in a row, they say, '
            'and read them to a roomful of people, and nobody could look at '
            'each other.\n\nHe sighs. He dips his pen. He begins a third '
            'line.',
        gives: {'reputation.crown': 1}),
    Echo(
        'dragon_tally',
        'A drover is telling the inn about Lowfold, and nobody will '
            'believe him.\n\n@Drover: I\'m saying it was lent. The whole '
            'flock. A ewe here, two there. I asked who\'d lent the first, '
            'and they all looked at their boots.\n\n@Innkeeper: Somebody must '
            'have started it.\n\n@Drover: They said that somebody had the '
            'sense to keep quiet.',
        value: 'village',
        gives: {'reputation.commonfolk': 1}),
    Echo(
        'dragon_tally',
        'There is a crate by the inn door with your name on it. It is '
            'shouting.\n\nInside are three lambs, very clean, and very angry. '
            'The label is tied on with wool.\n\n_Three of the best. I said I '
            'would. W. Calloway._\n\nYou cannot take three lambs where you '
            'are going. You sell them to a widow with a good field, and you '
            'make her promise about the field.\n\n+18 Silver',
        value: 'bought',
        when: "npc.wren_calloway.status != 'dead'",
        gives: {'gold': 18}),
    Echo(
        'dragon_tally',
        'An old man at the fire has come from the Tally at Lowfold. '
            'They read the whole book out, he says, every year, and it '
            'takes till dark.\n\n@Old man: There\'s one in it now that\'s not '
            'sheep. _Calloway, Tam. One soul._ They all stop for him. You '
            'could hear the wind.\n\nHe looks into his cup.\n\n@Old man: I went '
            'home and asked my lad to write mine down. Just so it\'s '
            'somewhere.',
        value: 'tam',
        gives: {'reputation.honor': 1}),
    Echo(
        'plague_corvin',
        'A man is sitting by himself on the grass, with a loaf. The '
            'buttons of his coat are done up right.\n\n@Corvin: Maud. Peter. '
            'And I called the little one Anna. I thought, somebody might '
            'ask me again.\n\nHe breaks the loaf, and holds out '
            'half.\n\n@Corvin: I don\'t preach now. I say them, mornings. It '
            'isn\'t an answer. It\'s only true.',
        value: 'named',
        gives: {'health': 8}),
    Echo(
        'plague_corvin',
        'The carters are laughing about a mad preacher in the Reaches, '
            'who stood on a block in the rain shouting about somebody who '
            'laughed in chapel.\n\n@Carter: One house, he had. One! And he\'d '
            'been giving it out as the whole Realm. Somebody told them, '
            'right to his face.\n\nThey think that it is a very good story. '
            'You had been right. You had been right in front of forty '
            'people.\n\nYou find that you do not want the rest of your '
            'supper.',
        value: 'exposed',
        gives: {'reputation.honor': -1}),
    Echo(
        'plague_fen',
        'Two boys go past the well in a hurry, one behind the other. '
            'The one in front has boots that are much too big for him. He '
            'has stuffed them with straw, and he walks like a '
            'king.\n\n@Second boy: It\'s my turn at the ford! You said! '
            'They\'re half mine!\n\nYou know those boots. You bought them '
            'once, for more than they were worth. You had wondered if you '
            'were being a fool.',
        value: 'paid',
        gives: {'health': 6}),
    Echo(
        'plague_fen',
        'There is a small packet for you behind the bar. It holds a '
            'silver ring, worn very thin, and a scrap of paper. The '
            'spelling is his own.\n\n_You never said. So I thort about it. I '
            'took the rest back, the ones I new. This one I dont no whose. '
            'You are good at asking peple. F._\n\nYou give it to the clerk of '
            'the parish, with the date and the place. It takes him nine '
            'days to find her.',
        value: 'kept',
        gives: {'reputation.honor': 2}),
    Echo(
        'plague_fen',
        'The lad has walked from Withy End. It is a long way. He has a '
            'spade on his back, and a question, and he has been getting it '
            'ready the whole time.\n\n@Fen: You said put it back, so I did. '
            'And nobody\'s sisters ate it. So who was it for?\n\nYou think '
            'about it honestly, and it takes a while. You say that you are '
            'not sure. You say that you had soup inside you when you said '
            'it.\n\n@Fen: All right.\n\nHe nods slowly. It seems to be the '
            'first answer anyone has given him that he can use. You buy him '
            'his dinner, and one to carry.',
        value: 'shamed',
        gives: {'gold': -2, 'reputation.commonfolk': 1}),
    Echo(
        'plague_line',
        'Your arms ache before you know why. Then you see it. The baker '
            'at the crossroads is passing loaves up to a wagon on a peel, '
            'nine foot of ash, wagging like a fishing rod.\n\n@Baker: It\'s '
            'how they did it in the Reaches. Bread down the pole, so that '
            'nobody need touch. It saved a deal of folk. I don\'t know whose '
            'idea it was.\n\nIt was the baker\'s. You only held on.\n\nShe '
            'throws you a roll. You catch it. You are rather proud of that.',
        value: 'fed',
        gives: {'health': 8}),
    Echo(
        'schism_garrow',
        'A man with a cough is mending the inn wall. He is slow, and he '
            'is doing it well. He sees you, and puts down the '
            'trowel.\n\n@Garrow: I brought my mam\'s ribbon back. I\'d had it '
            'all this time. I put it with the others. The one that sweeps, '
            'he went round it.\n\nHe looks at the wall for a bit.\n\n@Garrow: '
            'I\'d have hanged for that plate. I had soup.',
        value: 'fed',
        gives: {'reputation.honor': 1}),
    Echo(
        'schism_garrow',
        'There is a list on the notice post, from the assize. Such '
            'lists are always short, and always neat.\n\n_Garrow, labourer. '
            'Of the temple vault, by night, with a copied key. Two years at '
            'the quarries. He named nobody._\n\nWhoever gave him the key is '
            'not on the list. You had both known that he would not be.\n\nYou '
            'took a thief to the watch. It was the right thing, and it was '
            'the whole of the law. You read it again, to see if that helps.',
        value: 'watch',
        gives: {'reputation.crown': 1}),
    Echo(
        'schism_parting_gift',
        'A child sits down across from you at the trestle, and '
            'stares.\n\n@Child: My gran left a button there, and there was a '
            'thing next to it. She said that somebody had only just put it '
            'down, because it was still warm. She said, that\'s '
            'company.\n\nYou ask what sort of thing it was.\n\nThe child tells '
            'you. You had missed it on the road, now and then. You find '
            'that you have stopped.',
        gives: {'health': 6}),
    Echo(
        'orc_truth_oath',
        'A rider with ash on her thumb is letting her horse drink. She '
            'does not greet you. She looks at your hand, where you once '
            'closed it on a token.\n\n@Rider: Kesh asks nothing. She said to '
            'say so. She said, tell them that I am not asking.\n\nShe '
            'tightens a girth which was already tight.\n\n@Rider: She has '
            'kept your place at the fire. She says it is because nobody '
            'else fits in it.',
        gives: {'health': 8}),
    Echo(
        'mira_valley_coop',
        'An assessor is having trouble with his dinner. He has a paper '
            'beside his plate, and he keeps on reading it.\n\n@Assessor: They '
            'all have one now. Every valley from here to the ford. _Terms._ '
            'They make you write it yourself, in front of them, and they '
            'watch your hand.\n\nHe turns it over, as if there might be a '
            'mistake on the back.\n\n@Assessor: The worst of it is that they '
            'are perfectly fair.',
        value: 'recognized',
        gives: {'reputation.commonfolk': 2}),
    Echo(
        'saoirse_indirect_contact',
        'You have gone past the waymarker before you stop, and go '
            'back.\n\nThere is a blue thread round it, low down, where only '
            'somebody who was looking would look. It is tied in a hurry. It '
            'is quite new.\n\nIt says one word, and the word is _alive._ You '
            'leave it where it is. A mile further on, you notice that you '
            'are whistling.',
        when: "npc.saoirse_bellwether.status != 'dead'",
        gives: {'health': 10}),
  ];
}
