#!/usr/bin/env python3
"""Writes assets/scenes/through_their_eyes.json.

After each great event the reader lives it again for a few minutes as
somebody else: a hungry child, the boy on the ram, a mother on the other
side, the dragon. Then the hero says what they take from it (a lesson,
lib/data/lessons.dart). Later a frightened boy asks how to go on, and the
hero hands him one.

The prose here is plain on purpose: short words, short sentences, one
thought at a time. Run: python3 tool/story/eyes.py
"""
import json
import pathlib

OUT = pathlib.Path(__file__).parents[2] / 'assets/scenes/through_their_eyes.json'
scenes = []


def tidy(text):
    """One line per paragraph; a blank line between them."""
    return '\n\n'.join(p.strip() for p in text.strip().split('\n') if p.strip())


def scene(id, text, choices, who=None, variants=None):
    s = {'sceneId': id, 'arcId': 'through_their_eyes'}
    if who:
        s['viewpoint'] = who
    s['narrative'] = tidy(text)
    if variants:
        s['narrativeVariants'] = {k: tidy(v) for k, v in variants.items()}
    s['choices'] = []
    for n, (label, to, after, *rest) in enumerate(choices):
        c = {'id': f'{id}_{n + 1}', 'label': label, 'outcomeSuccessNode': to,
             'effects': dict(rest[0]) if rest else {}}
        if len(rest) > 1:
            c['condition'] = rest[1]
        if after:
            c['aftermath'] = tidy(after)
        s['choices'].append(c)
    scenes.append(s)


def back(id, flag, to, text, lessons, variants=None):
    """The hero again, choosing what they take from what they have seen."""
    scene(id, text, [
        (label, to, after, {'lesson': lesson, f'world_flags.{flag}': True,
                            'run_history': deed})
        for lesson, label, after, deed in lessons
    ], who='You', variants=variants)


# ---------------------------------------------------------------- harvest

HELPED = ('gold', 'wanderer_road', 'civilian_ration', 'royal_seal',
          'elf_ward_success', 'dwarf_mill_success', 'vampire_compel_success',
          'mercenary_guard')
TRIED = ('elf_ward_fail', 'dwarf_mill_fail', 'vampire_compel_fail')

line_open = """
    My name is Linnet Dunning and I am seven. My da is Hob Dunning. He is the biggest man in the village.
    Today we stood in the bread line. It was so quiet I could hear Mistress Orley's stomach. She said sorry to it.
    I counted the people in front. Then I counted the sacks. I am good at counting. I wish I was not.
    """
line_end = """
    There is Da, and me, and Cob. Cob is my brother. He is one. He used to shout all day long.
    He has stopped shouting. Everybody says what a good baby he is.
    Da does not say it. Da looks at him, and then looks at the wall.
    """
scene('eyes_harvest', line_open + """
    A stranger came down the hill last week. I saw. I see everybody.
    """ + line_end, [
    ('Hold Cob, so Da can carry the meal', 'eyes_harvest_feast', """
     He weighs less than our cat. I do not tell Da that. I say, I have got him, and I walk very straight.
     """),
    ('Tell Da a joke, so his face will move', 'eyes_harvest_feast', """
     I say, what did the wall say to the other wall? He says he does not know. I say, meet you at the corner.
     His mouth goes up on one side. It is the best thing that has happened all week.
     """),
], who='Linnet Dunning, aged seven', variants={
    **{f"flags.harvest_response == '{r}'": line_open + """
    Then the stranger from the hill did something about it. I saw. I see everybody. The line got a bit faster, and Mistress Orley cried into her apron, and it was the good kind.
    I decided I would marry that stranger, or else be one.
    """ + line_end for r in HELPED},
    **{f"flags.harvest_response == '{r}'": line_open + """
    The stranger from the hill tried to help, and it went wrong. I saw. I see everybody. Some of the grown-ups were cross about it.
    I was not cross. Nobody else had tried anything.
    """ + line_end for r in TRIED},
    "flags.harvest_response == 'ignored'": line_open + """
    A stranger from the hill came and looked at us, and then walked away. I watched the whole way to the end of the street. I thought, now they will turn round.
    They did not turn round. I kept watching for a bit, in case.
    """ + line_end,
})

scene('eyes_harvest_feast', """
    Then came the Thin Feast.
    It was Mira Talbot's idea. She stood on a bucket. She said, we are all sitting at home being hungry in the dark, and we may as well be hungry together with the lamp lit.
    So everybody brought what they had. We had one onion. The miller had some flour with bits in it. Old Tam brought a fiddle, and said you could not eat it, but you could try.
    It all went into the big pot. And it was soup! It was real soup! I had TWO bowls!
    Then Old Tam played, and Da danced. My da. He is as big as a barn, and he danced with Mistress Orley, and he trod on her foot, and she laughed so hard she had to sit down on the floor.
    I laughed until I got hiccups. Nobody had any food left at all, and it was the best night of my whole life.
    """, [
    ('Dance with Da, standing on his boots', 'eyes_harvest_night', """
     You stand on his feet and he does all the work. The whole room goes round and round, all gold. I could feel him humming through his shirt.
     """),
    ('Save the last of the bread for Cob', 'eyes_harvest_night', """
     I put it in my sock, so nobody would see. It was a clean sock. It was nearly a clean sock.
     """),
])

scene('eyes_harvest_night', """
    In the night I woke up, and it was too quiet.
    Cob sleeps next to me. He makes a little noise when he breathes, like a kettle a long way off.
    There was no kettle.
    I put my hand on him. He was cold. I said, Cob. I said it again.
    He did not do anything.
    """, [
    ('Scream for Da', 'eyes_harvest_morning', """
     I did not know I could be so loud. Da came through the door without opening it properly. There is still a mark.
     """),
    ('Put him inside my nightshirt, and hold him, and sing', 'eyes_harvest_morning', """
     I sang the counting song, because it is the only one I know all of. One for the sparrow. Two for the crow. My teeth were knocking together. I did not stop.
     """),
])

scene('eyes_harvest_morning', """
    Da sat on the floor with his back to the stove, and Cob inside his shirt, and me against his side.
    He rubbed and rubbed. He said please. He was not talking to me. I have never heard my da say please like that.
    Mira came, in her bare feet, in the frost. She had the last of her goat's milk. She said, I owe you more than that, Hob. I do not know what she meant. Da did. He nodded.
    We put it in him a drop at a time. Off a finger. All night.
    It got to be grey outside. Then it got to be pink.
    And Cob opened his mouth, and he SHOUTED.
    He shouted the whole house down. He was so angry! He wanted his breakfast! And Da put his big hand over his eyes, and his shoulders shook and shook, and Mira laughed, and cried, and said that is the ugliest sound I ever heard in my life, and do not let him ever stop.
    """, [
    ('Shout too', 'eyes_harvest_you', """
     So we did. All of us. The dog next door joined in. It was the loudest morning there ever was.
     """),
])

back('eyes_harvest_you', 'eyes_harvest', 'chapter1_harvest_end', """
    You hear about it the way you hear about everything in a village: from three people at once, over a wall.
    The Dunning baby nearly went in the night. He did not. You can hear him from here.
    Hob Dunning is out in the lane, mending his door. He looks up. His eyes are red, and he is smiling like a man who has been handed the moon.
    @Hob Dunning: Milk. It was only a cup of milk. All that, and it was a cup of milk.
    You stand there a while. You think about how close it was, and how small a thing turned it.
    What will you take with you from this winter?
    """, [
    ('share', 'Share, even when it is small. That soup was one onion each',
     """
     It was nothing. It was flour with bits in it. But it was everybody's nothing, all in one pot, and nobody in that room was hungry alone.
     You decide that you will remember the pot.
     """, 'Learned from the Thin Feast to share while it is small'),
    ('ask', 'Ask for help early. They were all starving behind closed doors, one wall apart',
     """
     Every house on that street was hungry, and every house was too proud to say so. Then somebody stood on a bucket and said it for all of them, and the whole village came with onions.
     You wonder what you have been carrying that you could have asked about.
     """, 'Learned from Mira Talbot to ask before it is desperate'),
    ('small', 'I cannot fix a famine. But I can carry one cup of milk',
     """
     The fields are still yellow. The winter is still long. Nobody mended that last night.
     But somebody ran barefoot through the frost with a cup, and a boy is shouting. You decide that is how big a thing needs to be.
     """, 'Learned from a cup of milk to do the part in front of you'),
])

# -------------------------------------------------------------- salt road

wat_open = """
    I am Wat. I am seventeen. I took the Crown's coin in spring, because the coin was for Mam and there were five of us at home.
    They put me on the ram. Near rope. You step when the others step.
    I grew up on this road, so I looked up at the wagons to see who was there. I wish I had not.
    My Uncle Tull was up there.
    He taught me to tie my boots. He was looking straight at me. He was not angry. He had the face he had when I fell in the river, when I was four.
    """
scene('eyes_road', wat_open + """
    And the Captain said, on my word.
    """, [
    ('Pull the rope, because everyone else is pulling', 'eyes_road_after', """
     That is how it works. They told us it would be courage. It is only that nobody wants to be the first one to stop.
     """),
    ('Look at Uncle Tull, and count out loud: one, two, three', 'eyes_road_after', """
     One for a wedding. Two for a fire. He taught me those as well. I saw his lips move. He was counting with me.
     """),
], who='Wat, a soldier, aged seventeen')

scene('eyes_road_after', """
    It ended.
    They signed a paper. A paper! We stood there with the rope in our hands, and somebody said, go home.
    My legs would not work. I sat down in the road. I was crying, and I could not make it stop, and then someone sat down next to me. He smelled of horse.
    @Tull: You have got tall.
    I said, I would have hit you. I said, Uncle, I would have pulled, I was pulling.
    @Tull: I know. I had a brick in my hand. I would have dropped it on you.
    We both looked at the brick. It was still there. It was such a stupid little brick.
    Then he started to laugh. And I did. We could not stop. We held on to each other and howled like dogs, in front of everybody.
    """, [
    ('Go and eat with the carriers', 'eyes_road_you', """
     A woman put a bowl in front of me. She did not say one word about the ram. She gave me the big spoon.
     """),
    ('Ask Uncle Tull if I can still come home', 'eyes_road_you', """
     He looked at me as if I had gone simple. He said, whose bed do you think that is?
     """),
], variants={
    "flags.rebellion_salt_road_outcome == 'regime_change'": """
    I put my pike down.
    I did not decide to. My hands did it. I put it down gently, as if it was asleep. Then the lad next to me put his down. Then it went all along the line, forty of us, like rain starting.
    I walked across that road. It is not a wide road. It was the longest walk I ever did.
    And Uncle Tull got down off his wagon with a brick in his hand.
    I said, I am sorry. I said, I was pulling, Uncle, I was really pulling.
    @Tull: I know. I was going to drop this on you.
    We both looked at it. It was such a stupid little brick.
    Then he let go of it, and he got hold of me, and he did not let go of me for a very long time.
    """,
    "flags.rebellion_salt_road_outcome == 'crushed'": """
    We won.
    I did not know winning would be so quiet. There was grain all over the road, and people sitting in it.
    I found Uncle Tull by his wheel. His leg was wrong. I thought, he will spit at me. I would have let him.
    I got down on my knees and I tied his leg up with my belt. My hands were shaking so much that he had to help me with the knot.
    @Tull: Other way. Over, then under. I have told you and told you.
    That was when I started to cry. He put his hand on my head, on my helmet. He knocked on it, twice, like a door.
    @Tull: Are you still in there, lad?
    I did not know. I told him I did not know.
    @Tull: Then come and find out. Not today. When you can. There is always a bowl.
    """,
})

back('eyes_road_you', 'eyes_road', 'event1_coda', """
    You were there too. You saw a ram, and a roof of boards, and twelve helmets.
    One of the helmets was called Wat. He has an uncle, and big feet, and he counts when he is frightened.
    Tull tells you the story himself, on the road out. He tells it as a joke. He has to stop twice.
    @Tull: You know what gets me? He said sorry. He had a sword on him. And he said sorry, like he had broken a cup.
    What will you take with you from the Salt Road?
    """, [
    ('other_side', 'There was a frightened boy under every one of those helmets',
     """
     You had thought of them as the garrison. It is a good word. It has no faces in it.
     You decide to be careful of words like that.
     """, 'Learned on the Salt Road that the other side has a mother too'),
    ('speak_early', 'Nine silver was unfair from the first day. Somebody should have said so then',
     """
     It was one coin more, and then one more, and everybody grumbled, and nobody spoke. And then there was a ram.
     Small things are cheap to say. You decide to say them.
     """, 'Learned on the Salt Road to speak while it is small'),
    ('anger', 'They had every right to be angry. Anger very nearly killed that boy',
     """
     It got them up on the wagons, and nothing else would have. But it was not anger that got them down again.
     You decide that you will let it wake you, and you will not let it drive.
     """, 'Learned on the Salt Road that anger is a match and not a map'),
])

# -------------------------------------------------------------------- war

asta_open = """
    My name is Asta. I live on the north side of the river. You would call me the enemy.
    I have a cow, and a bad knee, and one son. Eyvind. He is nineteen, and he eats like a horse, and he leaves his wet boots in front of my fire every single night.
    We had a fight the morning he left for the war. It was about the boots.
    I said, one day I will throw those boots in the river. He said, one day you will miss them, Mam. And he kissed the top of my head, and I said, get off, I have the milking to do.
    I did not look round. I had the milking to do.
    """
scene('eyes_war', asta_open, [
    ('Go to the gate every evening, and look down the road', 'eyes_war_letter', """
     I told the neighbours I was looking for the cow. The cow was behind me the whole time. They were very kind about it.
     """),
    ('Scrub the floor where his boots go', 'eyes_war_letter', """
     I got it so clean. Eleven years of mud. Then I stood and looked at it, and it was the worst thing I ever saw.
     """),
], who='Asta, a mother in the Northern Reach')

letter = """
    Our boys sew a letter into the left boot before they march. It is in case.
    I sat down at the table. I put my good shawl on first. I do not know why. It seemed like he was coming.
    @Eyvind's Letter: Mam. If you have got this then I am late for supper. I am sorry.
    @Eyvind's Letter: You were right about the boots. They let in water.
    @Eyvind's Letter: I heard you say get off, and I knew what it meant. I always knew what it meant. Do not go about thinking that I did not know.
    @Eyvind's Letter: Give the cow my love. Eat something.
    """
scene('eyes_war_letter', """
    There was a treaty. No more war. Everybody came out of their houses and stood about in the road, not knowing what to do with their arms.
    And a man came along with a sack. The crown's people had sent our letters home.
    """ + letter, [
    ('Read it again', 'eyes_war_you', """
     I read it until the lamp went out. Then I found that I did not need the lamp.
     """),
    ('Get up, and eat something', 'eyes_war_you', """
     Bread. I could not taste it. I ate all of it. He asked me to.
     """),
], variants={
    "flags.war_with_northern_reach_outcome == 'northern_victory'": """
    We won. They rang every bell in the valley. My neighbour danced in the road with a goose.
    I put out two bowls.
    A man came up the lane with a sack on his shoulder. He was not dancing. When he saw me at the gate, he took his hat off, and I knew. I said, no, thank you. I said it very politely, as if he was selling something.
    """ + letter,
    "flags.war_with_northern_reach_outcome == 'aldric_victory'": """
    We lost. They told us at the well. We are to have a new flag. I thought, I do not mind what flag. I only want to know who is walking home.
    The men came back in ones and twos. I looked at every face.
    Then somebody put a letter in my hand. It was late, and it smelled of smoke, and one corner was black. Somebody on the other side had pulled it out of a fire. I never learned who. I pray for them every night.
    """ + letter,
})

back('eyes_war_you', 'eyes_war', 'event2_coda', """
    A carrier from the north tells you about her. He has carried forty letters this month. He remembers all the doors.
    @Carrier: She asked if I was hungry. I had just handed her that, and she asked if I was hungry. She gave me his supper.
    He blows his nose for a long time.
    @Carrier: She has put the boots back in front of the fire. She steps round them.
    You are very far from home. You find that you are thinking about somebody.
    What will you take with you from the war?
    """, [
    ('say_it', 'I will say it to them while they can still hear me',
     """
     You think of a name. You know exactly what you would say. It is not long. It would have taken less time than the milking.
     You decide that you will not wait to be late for supper.
     """, 'Learned from a letter in a boot to say it while they can hear'),
    ('cost', 'Forty farms and a well. And she would have given it all for his wet boots',
     """
     They argued over that ground for thirty years. Nobody ever put the boots on the scale.
     You decide that next time, before anybody shouts, you will ask who is going to pay.
     """, 'Learned from Asta of the Reach to count the cost first'),
    ('grief', 'She was breaking, and she fed a stranger. I want to be like that',
     """
     She had one supper too many and all that love, and nobody left to put it in. So she gave it to the man at the door.
     You decide that this is what it is for.
     """, 'Learned from Asta of the Reach that grief is love, still working'),
])

# ------------------------------------------------------------ sun temple

scene('eyes_temple', """
    I am Tansy, and I am eleven, and I have the loudest voice in the Capital. It has been measured.
    The Speaker has got a bad throat. They can say nine words a day before it hurts. So they whisper, and I SHOUT IT. That is my job. I get paid in horehound drops.
    People think the Speaker is always sad and holy. They are not! Once, a pigeon sat on Master Bellik's hat for a whole sermon and he did not know. The Speaker used up four of their nine words on it.
    @Ash-Speaker: Nobody tell him. Please.
    I laughed so much that I had to be a cough.
    Master Bellik believes one thing about the temple, and the Speaker believes a different thing. They have been cross for years and years. But he sweeps the step before the Speaker comes, every day. So they will not slip. He thinks nobody has noticed.
    I notice.
    """, [
    ('Save one horehound drop for Master Bellik', 'eyes_temple_after', """
     He said he does not care for sweets. Then he put it in his cheek. It clicked on his teeth all the way through the noon bell.
     """),
    ('Tell the Speaker who sweeps the step', 'eyes_temple_after', """
     The Speaker went very still. Then they spent two words, and they were expensive ones.
     @Ash-Speaker: I know.
     """),
], who='Tansy, aged eleven')

scene('eyes_temple_after', """
    We have got a kitchen now, instead of a temple. I call the hours. I am not always right about them, but I am always HEARD.
    There is one empty seat at every table. It is for people who do not believe any of it. I asked, why do they get the best seat? And the Speaker used up seven whole words.
    @Ash-Speaker: Because they came anyway. That is braver.
    Master Bellik will not come in. He stands across the road at supper time and looks at the light in the door.
    So tonight I took a bowl out to him. I did not shout. I can do it, you know. I can be quiet, if it is important.
    I said, you do not have to agree with us. It is only soup.
    He looked at it for ages. Then he sat down on the kerb, in his good coat, in the wet, and he ate it. And there was water running all down his face into the soup, and he never said a word about it, and nor did I.
    """, [
    ('Sit down next to him', 'eyes_temple_you', """
     The kerb was freezing. I stayed until he had finished. He said it wanted salt. I said it had some now.
     """),
], variants={
    "flags.sun_temple_schism_outcome == 'zealot_uprising'": """
    I do not want to tell this bit.
    They were our people. They had held lamps. I knew their names. I had shouted for them.
    I had gone to get horehound drops. I ran all the way back. I had them in my hand.
    People said, do not look, Tansy. So I sat on the top step. I thought, if I sit here, then it will still be before.
    I have got the loudest voice in the Capital. And I could not make one sound.
    Master Bellik came. He put his coat over the Speaker, and tucked it in at the edges, like you do for someone asleep. Then he sat down by me. He is a very old man. He was shaking all over.
    @Bellik: They were wrong about everything. Everything! And I would have swept that step for them for another twenty years.
    I opened my hand. The drops had all melted together. I gave him half.
    """,
    "flags.sun_temple_schism_outcome == 'faith_abandoned'": """
    Nobody won. Everybody just went home.
    It was a bit less each day. First there was no singing. Then there was no soup. Then one morning I went to call the hour, and there was only a cat.
    The Speaker trims lamps at the corn-hall now, up a ladder. I hold the ladder. I still get paid in horehound.
    I asked if they were sad. They thought about it for three whole lamps.
    @Ash-Speaker: Yes. Hold the ladder.
    So I did. And then I saw who was sweeping the floor under us. He had brought his own broom.
    He does not even work there! He looked up, and he went red.
    @Bellik: There was oil. Somebody might slip.
    And the Speaker laughed. They have hardly got any voice, so it was only breath. But I know what I heard. I hear EVERYTHING.
    """,
})

back('eyes_temple_you', 'eyes_temple', 'event3_coda', """
    Tansy tells you all this at the gate, at the top of her voice. A man across the street drops a cabbage.
    Then she stops. She looks at her shoes. When she speaks again, you have to bend down to hear it.
    @Tansy: They both loved the same place. That is what I do not understand. They both loved it, and that is what they were fighting about.
    You do not have an answer. She does not seem to be waiting for one. She puts something sticky in your hand and runs.
    It is half a horehound drop. What else will you take with you from the temple?
    """, [
    ('doubt', 'Everyone who did harm here was completely sure',
     """
     The gentle ones all had a question in them somewhere. You think back, and you cannot find one that did not.
     You decide to keep a small question in your pocket, next to the horehound.
     """, 'Learned from the Sun Temple to go slowly when sure'),
    ('forgive', 'They carried that fire for twenty years. I will put mine down',
     """
     There is a thing you have been carrying. You know the weight of it so well that you had stopped noticing.
     You do not decide that it was all right. It was not all right. You only decide that your hands are tired.
     """, 'Learned from the Sun Temple to put an old hurt down'),
    ('differ', 'He thought they were wrong, and he swept their step. Every day',
     """
     You have lost people over less. An opinion, once. A song.
     You think of an old man with a broom, being furious and careful at the same time. You decide there is room for both.
     """, 'Learned from Bellik that you can love someone who disagrees'),
])

# ----------------------------------------------------------------- dragon

scene('eyes_dragon', """
    I had three.
    I sang to them. You would not have heard it. It is very low. It goes through the stone.
    Two of them had stopped answering. It was the cold. I knew. I sang to them anyway. A mother does not stop because there is no answer.
    But the third one knocked.
    Every evening. I sang, and he knocked. He was so strong! He was in such a hurry! I told him about the wind. I told him, wait, little one. Wait until you see it.
    I went out to hunt. I was gone for one night.
    When I came home, I sang.
    """, [
    ('Sing again', 'eyes_dragon_after', """
     I sang all night. I thought he might be sleeping.
     """),
    ('Search', 'eyes_dragon_after', """
     Under every stone. Then every hill. Then every roof. I was careful at first. I want that to be known. I was careful for a long time.
     """),
], who='The Grey Dam of Skell Ridge')

scene('eyes_dragon_after', """
    One of the small ones walked out to me.
    All the others had sharp things. This one had open hands. It came so slowly. I could smell how afraid it was. It came anyway.
    It put something down on the stones. It wrapped its own skin round it, so that it would not roll.
    I sang.
    And there was a knock.
    I have lived for nine hundred winters. I have seen the sea freeze. I have no word for that sound. I will tell you what I did. I breathed on him, and I told him about the wind, all over again, from the beginning.
    I could have burned that place. They had sharp things, and I was very angry. I looked at them. They were so small, and they were all standing in front of something.
    I know what that is. So I went home.
    """, [
    ('Sing', 'eyes_dragon_you', """
     He knocks before I have finished. He has no manners at all. He is perfect.
     """),
], variants={
    "flags.dragon_of_skell_outcome == 'bound'": """
    One of the small ones came out, and it spoke to me in my grandmother's words.
    I had not heard them since I was no bigger than a horse. I did not think that any of you remembered. The voice broke in the middle. It said them badly. It said them all.
    What was taken from you, I will look for, as if it were my own.
    Do you know how long I had been looking alone?
    I put my head down. I was so tired. It did not run. It put out its hand, and there was no sharp thing in it, and I felt it shaking.
    I went back to the hill. I still have two who do not answer. But that evening I sang, and I thought: somewhere, there is someone else listening for him too.
    """,
    "flags.dragon_of_skell_outcome == 'fled'": """
    They put out my fire. They rang bells until my skull was full of them. I could not hear him. How could I hear him, with all that noise?
    I went round once. I went slowly. I sang as loudly as I could.
    Perhaps he knocked. I do not know. I will never know.
    It is cold here, in the north. There is nothing here to burn. I have made a nest anyway. I have made it the right size.
    In the evening I sing. It goes down into the stone, and the stone goes everywhere. It goes a long way. Perhaps it goes far enough.
    I leave a space, at the end. In case.
    """,
    "flags.dragon_of_skell_outcome == 'slain'": """
    It did not hurt for very long. I would like you to know that, because one of the small ones was crying.
    I was on the stones. I could not get up. My legs would not do it. And then I heard him.
    He was so close! He was behind a door. It was only a little wooden door.
    He was knocking.
    I got to it. I do not know how I got to it. I put my mouth against the wood, and I sang. There was not much left of me to do it with. But it does not need much. It is very low.
    I told him about the wind. I told him, wait until you see it.
    And he knocked, and he knocked, and he knocked.
    """,
})

back('eyes_dragon_you', 'eyes_dragon', 'dragon_coda', """
    You wake in the dark on the road down from Skell Ridge, and your face is wet.
    You had thought it was a dream. But when you put your hand flat on the ground, you could swear there is something in the stone. It is too low to hear. It is almost a tune.
    Wren Calloway said it to you once. You did not know what she meant. My da threw a stone at her, she said. He died thinking that she was only a beast.
    You sit there until it gets light, with your hand on the ground.
    What will you take with you from the ridge?
    """, [
    ('ask_why', 'Everyone asked how to stop her. Hardly anyone asked why',
     """
     It was such a small word. It would have cost nothing. There are graves in Lowfold that it might have saved.
     You decide to ask it first, from now on. Even when there is fire. Most of all when there is fire.
     """, 'Learned on Skell Ridge to ask why before striking'),
    ('guard', 'She was not a monster. She was a mother, standing in front of something',
     """
     You think of the hard people you have known. The shouters. The ones with walls. You wonder what was behind them, and whether anybody ever looked.
     You decide that you will look.
     """, 'Learned on Skell Ridge that everything fierce is guarding something'),
    ('taken', 'Somebody picked up something lovely, and did not ask whose it was',
     """
     That was all it was, to begin with. One person, one pair of hands, one bright thing on the ground. They must have been so pleased.
     You turn out your own pockets, there on the road, and have an honest look.
     """, 'Learned on Skell Ridge to ask who is missing it'),
])

# ----------------------------------------------------------------- plague

scene('eyes_plague', """
    I am Fen. I am thirteen. I dig.
    Da dug, and his da dug. It is a good trade. Nobody ever shouts at you.
    I have a barrow with a squeaky wheel. I did not oil it. Hendrik offered. I said no. If it squeaks, people hear it, and they can get their children away from the window.
    I made a rule. I do not cry on the way there. I can do it on the way back, if there is time. There is never time.
    I did number eleven today. Number eleven was my da.
    I did his extra deep. I made the corners square. He liked a square corner.
    And then there was number twelve, so I went and got the barrow.
    """, [
    ('Keep going. There are nine more', 'eyes_plague_after', """
     It is a good trade, because you always know what to do next. That is the best thing about it. That is the only thing about it.
     """),
    ('Stop. Only for a minute. Sit down by Da', 'eyes_plague_after', """
     I told him how many. He would want to know. I told him, I am keeping the corners square.
     """),
], who='Fen, the gravedigger\'s boy, aged thirteen')

tob = """
    Tob does not hear. He writes on a slate. He keeps the inn, and he keeps a brown teapot, and he always looks as if he is thinking about something else.
    I was in the yard. I was washing the spade. I had washed it already. I think I had been washing it for quite a long time.
    He took it off me. He just took it, and leaned it on the wall. Then he held up his slate.
    @Tob: WHO LOOKS AFTER YOU?
    I said, I am all right. He tapped it again. WHO.
    I tried to say nobody. It is only a little word. It would not come out. My mouth went all the wrong shape.
    And he put down the slate, and he put down the teapot, and he put his arms round me. And I had mud all over me, and he did not care.
    I was so loud. I was so loud, and he could not hear it. But he could feel it. I know, because he held on tighter.
    """
scene('eyes_plague_after', """
    They took the rope down today. It is over. People were knocking on doors, and laughing. Somebody kissed Yssa, and she fell asleep in the middle of it.
    I did not know where to go. I have only got the one job.
    """ + tob, [
    ('Go in, and let him make the tea', 'eyes_plague_you', """
     There were three cups on the table. One was his. One was for whoever came. He turned the other one over and showed me. He had scratched FEN on the bottom.
     He had done it weeks ago. It was only waiting for me to come in.
     """),
], variants={
    "flags.plague_hollow_reaches_outcome == 'spreads_to_capital'": """
    It got out. It has gone down the road to all the other towns.
    I thought, they will have a boy like me. In every one of those towns. I wish I could tell them about the corners.
    """ + tob,
    "flags.plague_hollow_reaches_outcome == 'mysteriously_ends'": """
    It stopped. It just stopped. Everybody woke up, and they were better.
    They were all laughing and holding on to each other. And I thought: one day. If it had stopped one day sooner. I was so angry, and I had nobody to be angry at.
    """ + tob,
})

back('eyes_plague_you', 'eyes_plague', 'event4_coda', """
    You pass the inn at Withy End on your way out. The barrow is in the yard. Somebody has oiled the wheel.
    Through the window you can see the boy. He is asleep with his head on the table and his mouth open. There is a blanket on him. It has fallen off one shoulder. As you watch, Tob comes and puts it back.
    He sees you at the glass. He writes on his slate, and holds it up.
    @Tob: 14 HOURS SO FAR.
    You had walked past that boy with his barrow every day. You had thought, how brave he is. You had not thought to ask him if he was all right.
    What will you take with you from the Reaches?
    """, [
    ('stay_close', 'Nobody could mend it. Tob only held on. That was the help',
     """
     You have stood in so many doorways, saying that you did not know what to say. And so you went away again.
     You did not have to say anything. You could have made the tea.
     """, 'Learned at Withy End that being there is enough'),
    ('rest', 'He would have dug until he fell in. I have been doing the same',
     """
     You sit down on a wall. You had not meant to. You count how many days it has been, and then you stop counting, because it is silly.
     The road will still be there in an hour. You shut your eyes. It feels like stealing. It is not.
     """, 'Learned at Withy End that rest is part of the work'),
    ('limits', 'He did it all right, every corner square. And he still lost his da',
     """
     You did things right here, too. And there are still doors with nobody behind them.
     You have been going over it and over it, looking for the mistake. You decide to stop. Sometimes there is no mistake. There is only sorrow, and it is not a punishment.
     """, 'Learned at Withy End that you can do it right and still lose'),
])

# ------------------------------------------------------------------ crown

mop_open = """
    They call me Mop. It is because of my hair, and also because of the mop.
    I am twelve. I work in the palace kitchens. Nobody ever looks at me. It is brilliant. I have seen a duke pick his nose. I have seen two bishops fight over a pie. I once stood in a corner for a whole secret meeting, and at the end they gave me the cups.
    """
scene('eyes_crown', mop_open + """
    Tonight, Cook gave me the tray for upstairs. The BIG upstairs. She said, that is for the new King. Do not talk, do not trip, and do not touch the custard.
    There are two hundred and six stairs. I touched the custard on the ninetieth.
    """, [
    ('Smooth over the custard with my thumb', 'eyes_crown_night', """
     You could hardly tell. It looked like a custard with a story.
     """),
    ('Practise my bow on a suit of armour', 'eyes_crown_night', """
     It went very well. Then its arm fell off. I put it back. If anybody asks, it was already waving.
     """),
], who='Mop, of the palace kitchens, aged twelve', variants={
    "flags.succession_crisis_outcome == 'marrow_ascends'": mop_open + """
    Tonight, Cook gave me the tray for upstairs. The BIG upstairs. She said, that is for the new Queen. Do not talk, do not trip, and do not touch the custard.
    There are two hundred and six stairs. I touched the custard on the ninetieth.
    """,
    "flags.succession_crisis_outcome == 'regency_council'": mop_open + """
    Tonight, Cook gave me the tray for the new Council. Seven of them, and they have been shouting since noon. She said, do not talk, do not trip, and do not touch the custard.
    There are two hundred and six stairs. I touched the custard on the ninetieth.
    """,
    "flags.succession_crisis_outcome == 'civil_war'": mop_open + """
    Then the shooting started in the Hall, and I was under a bench with a custard.
    I had been taking it to somebody. I do not remember who. There was a noise like the whole roof was coming down. I put my arms round the bowl. I do not know why. I thought, Cook will kill me.
    """,
})

scene('eyes_crown_night', """
    I knocked. Nobody answered. So I went in.
    King Tobias was sitting on the floor. On the FLOOR. In the dark, behind the big bed, with his knees up. He had his crown-day coat on. He had been crying, and he had wiped it on the curtain.
    I know about hiding places. That was a good one. I nearly went out again.
    @Tobias: Is that custard?
    I said, yes, sire. I said, there is a thumb in it.
    He looked at it. He looked at me. And he laughed, and it turned into the other thing, and then back again.
    @Tobias: What is your name? I have been King for nine hours, and nobody has told me one true thing. And you told me about the thumb.
    I said, Mop. I said, are you all right? You are not supposed to ask a king that. But he was on my side of the bed.
    @Tobias: I do not know how to do it, Mop. They all knelt down, and I thought, oh, no. They think that I know.
    """, [
    ('Sit down on the floor and share the custard', 'eyes_crown_you', """
     We only had the one spoon. I said, Cook does not know how to do it either. She makes it up, and then she shouts. He said that was the best advice he had been given all day.
     """),
    ('Tell him the truth: nobody downstairs knows what they are doing either', 'eyes_crown_you', """
     I told him about the duke, and the bishops, and the pie. He had to put his sleeve in his mouth. When I left, he was sitting on the bed. It was a start.
     """),
], variants={
    "flags.succession_crisis_outcome == 'marrow_ascends'": """
    I knocked. A voice said, come. So I went in.
    Queen Ysolde was at her desk. She had nine candles, and a hundred papers, and a very straight back. She did not look up. Nobody ever does.
    I put the tray down. And I saw her hand. It was flat on the desk, and she was pressing on it, hard, with the other one. It was shaking, and she was making it stop.
    I should have gone. I said, my gran does that. When she is frightened.
    It was so quiet. I thought, well, that is my head gone.
    @Ysolde: And what does your gran do about it?
    I said, she has a pudding, ma'am.
    She looked at the custard. She looked at the thumb. Then the Queen of the whole Realm let go of her own hand, and it shook, and she let it. She picked up the spoon.
    @Ysolde: I have wanted that chair for thirty years. I sat down in it this morning, and it was only a chair. You will not repeat that.
    """,
    "flags.succession_crisis_outcome == 'regency_council'": """
    They were all shouting. It was about salt. There was a lord on his feet, and a guild lady banging on the table with a shoe.
    I went round with the custard. Nobody looks at me. They held out their bowls, and they did not stop shouting.
    Then I got to the last one. He was by the window, all on his own. It was the man from the docks. He had come up to watch, and he had got lost, and he had been too shy to leave.
    I said, it is only salt. My mam puts it on the step when it is icy. Why are they so cross?
    I was not being quiet enough. It all stopped. Seven of the greatest people in the Realm turned round and looked at me. I wanted to be a curtain.
    And the guild lady put her shoe down.
    @Guild Lady: What does your mam pay for it? The salt.
    So I told her. And they all went very quiet. Nobody had known. Nobody in that whole room had known.
    """,
    "flags.succession_crisis_outcome == 'civil_war'": """
    There was somebody else under the bench.
    He was a soldier of the Fourth. He was huge. He had a moustache. He was lying flat on his belly with his hands over his head, and his eyes shut tight, and he was saying his prayers.
    Then the ceiling fell in, a bit. He grabbed hold of me and pulled me under him. All the bits came down on his back. I could hear them.
    It went on for ever. He smelled of onions.
    @Soldier: I have a girl your age. I have a girl your age. I have a girl your age.
    He was not telling me. He was holding on to it, like you hold on to a rail.
    When it stopped, we were both white with dust, like two ghosts. I still had the bowl. I do not know how. There was a thumb in it, and some ceiling.
    I held it out. I did not know what else to do. And that great big man sat down on the floor of the Hall, with his sword beside him, and he ate a spoonful, and he cried like anything.
    """,
})

back('eyes_crown_you', 'eyes_crown', 'event5_coda', """
    You meet Mop on the kitchen steps, on your way out of the palace. The child is scraping a bowl with great attention.
    @Mop: You were in there with them. All the big ones. Do you know what? I used to think that there was a room.
    @Mop: I thought there was a room somewhere, and in it there were some grown-ups, and they knew what was going on. And I thought, when I am big, they will let me in.
    Mop licks the spoon.
    @Mop: I have been in all the rooms now. It is not in any of them.
    You want to say something wise. You sit down on the step instead. Mop passes you the bowl.
    What will you take with you from the palace?
    """, [
    ('mask', 'They are all afraid, right to the top. So it is all right that I am',
     """
     You have spent such a long time waiting to feel ready. You thought that everybody else did.
     You finish the custard. It is very good. You decide to go on without being ready.
     """, 'Learned from a kitchen child that everybody is a little afraid'),
    ('chair', 'It is only a chair. What matters is who it is for',
     """
     All that blood and silver, over somewhere to sit. And the only useful thing that happened in the whole palace was somebody bringing somebody their supper.
     If anyone ever hands you a chair, you will ask who is hungry.
     """, 'Learned from a kitchen child that a title is a job'),
    ('quiet', 'The one person who saw everything was the one nobody looked at',
     """
     How many times have you held out your cup, and not looked to see who filled it?
     You ask what Mop is short for. Nobody has ever asked before. It takes quite some time to tell, and you listen to all of it.
     """, 'Learned from a kitchen child to listen to the quiet ones'),
])

# ------------------------------------------------------------------ ships

sela_open = """
    My name is Sela. I am nine. I was born in a house, but I do not remember it. I remember the ship.
    Our ship is called Full Bowl. We name them for what we have not got. My father painted it on the inside, where it is private. I am allowed to touch the letters before I go to sleep.
    At home, it stopped raining. It stopped for four years. We ate the goats. Then we ate the seed. My little sister was called Enna. I am not going to talk about Enna.
    Then somebody said, there is land across the sea, and it is green.
    """
scene('eyes_ships', sela_open + """
    I had never seen green before. I thought they had made it up. And then one morning everyone ran to one side of the ship, and the whole ship leaned, and there it was.
    I cried. It was so beautiful. And there were people on it, and they were all running, and they were screaming.
    I looked behind me to see what was so frightening. There was only us.
    """, [
    ('Ask Father why they are afraid of us', 'eyes_ships_after', """
     He was tying on his sword. He stopped. He did not answer me, and he did not look at me for the rest of that day.
     """),
    ('Wave', 'eyes_ships_after', """
     There was a boy on the shore. He had a rope in his hands. He was about as big as me. I waved. He did not know what to do. He nearly waved. I saw his hand.
     """),
], who='Sela, aged nine, from the red ships')

scene('eyes_ships_after', """
    They have put sticks in the ground. This side is ours, and that side is theirs. I am not allowed past the sticks.
    There is a tower on the other side. When the tide comes in, it goes bong, bong, bong. I like it. It is like a very big person saying, it is all right.
    I have a whistle made of bone. It was Enna's.
    So one morning, when it went bong, bong, bong, I blew it. Three times. I only wanted to see.
    It was quiet. I thought, now I am in trouble.
    And then the bell rang again. It was the wrong time! There was no tide! It just went bong. One little one. All on its own.
    It was for ME.
    I ran up and down the beach. I could not stop. I was shouting, somebody said hello! Somebody said hello!
    """, [
    ('Blow the whistle again', 'eyes_ships_you', """
     We do it every day now. Morning and evening. I do not know who it is. I think it is the boy with the rope. I think that he is my friend.
     """),
], variants={
    "flags.foreign_invasion_outcome == 'repelled'": """
    We did not get to land. There was a big chain, and there was fire. Father came back in the last boat. Uncle did not.
    Now we are going away again. It is getting smaller. All that green.
    Nobody is talking. Mother is counting us. She counts us every hour, and she always gets the same number, and she always does it again.
    I have a whistle made of bone. It was Enna's. I stood at the back, and I blew it. Three times. It was only to say goodbye.
    We were a long way out. It was foggy. And then I heard a bell. It was very, very small.
    One. Two. Three.
    I thought they hated us. I do not know why anybody would ring back. But Mother heard it too. She stopped counting. She put her face in my hair.
    She said, one day. She said, perhaps one day, if we ask.
    """,
    "flags.foreign_invasion_outcome == 'full_invasion'": """
    They gave us a house!
    It has a door, and a bed, and a window with a pot in it. Mother walked round and round, touching the walls. She was laughing. She said, look, it does not move!
    I got into the bed. There was something under the pillow. It was a doll. It was made out of rope, and somebody had sewn a blue dress on it.
    It was not a new doll. One of its hands was all chewed.
    I thought about it for a long time. I thought, nobody gives away a doll like that. I thought, you would only leave her behind if you had to run.
    I had a doll like that, in the house that I do not remember. Mother told me. She said that there was no time to go back.
    I went out to where Mother was laughing. I held it up. And she stopped laughing.
    """,
})

back('eyes_ships_you', 'eyes_ships', 'event6_coda', """
    Sten Quill has started a new page in his ledger. He turns it round for you to see. The red ships have had a page to themselves since the first sail, and the column that says Whence has always been empty. Now there is something in it.
    @Sten: We pulled one of them out of the water. He has a few of our words. I asked where they came from. I expected a place.
    He has written down the answer just as it was given. Four words, very neat.
    _Where it stopped raining._
    @Sten: I hated them, you know. It was a great comfort. I am rather annoyed about it.
    Down on the shingle, a small boy with a rope is staring out to sea.
    What will you take with you from the coast?
    """, [
    ('stranger', 'They ran from something, just like us. I never thought to ask what',
     """
     You had seen red sails, and you had seen fire. You had not seen a child who had never met the colour green.
     You will meet other strangers. You decide that you will ask them the question while there is still time to be told.
     """, 'Learned from the red ships that nobody leaves home for fun'),
    ('home', 'Her home was a ship, and a mother who counted her every hour',
     """
     You have been such a long time on the road. You used to think that you had no home at all.
     You think about who would notice, if you did not come in by dark. There is a name. There are, when you are honest, several.
     """, 'Learned from the red ships that home is who counts you'),
    ('boundary', 'My heart breaks for her. And I would still stand on that wall',
     """
     Both are true, and it hurts to hold them. It would be easier to hate her. It would be easier to open every gate.
     You decide to do the hard thing. You will keep the wall, and you will ring the bell.
     """, 'Learned from the red ships that kind can still say no'),
])

# ----------------------------------------------------------------- legion

scene('eyes_legion', """
    I am the dog.
    I have a good fire. I have a good man. He smells of bread. His name is Bram, but he does not know that I know that.
    There is also a girl. She is mine. I have had her since she was small enough to ride on me. She went away down the road with the others, and she smelled of being brave. She said, stay, and look after Da.
    So I stay. I look after Da. It is a big job.
    Then the bad cold came. It came to the door, and it had her voice.
    It said, Da, it is me. Open the door.
    And my man cried out, and he ran.
    But it did not smell of her. It did not smell of anything. I have never been so frightened in my life.
    """, [
    ('Lie down across the door', 'eyes_legion_after', """
     I am quite a heavy dog when I want to be. He pulled at me. He shouted at me. He has never shouted at me before. I shut my eyes, and I stayed.
     """),
    ('Show all my teeth. Even to him', 'eyes_legion_after', """
     I did not like it. It is the worst thing I have ever done. He looked at me, and he looked at the door. And then he sat down on the floor, and he put his arms round my neck, and he shook. I put my teeth away.
     """),
], who='The dog at the Lamb and Latch')

scene('eyes_legion_after', """
    Now it has gone away. I went round and smelled all the corners. It is all right.
    They let the fires burn up big again. A man dropped a sausage. It was the best day.
    My man still says her name, in the night. He says it to the ceiling. So I get up on the bed. I am not allowed on the bed. He moves over.
    Every evening I go and sit at the end of the lane. I sit until it is dark. Then I go in, and look after Da. Then the next day I do it again.
    People say, poor old thing. She is still waiting. They do not understand.
    It is not sad, waiting. You only have to know who for.
    Tonight there is rain. My man has put the light on the sill. The one with the good hands is here, the one who helped us. There is a hand on my head. The fire is warm all down one side.
    I put my chin on a foot. I keep one ear up.
    You never know.
    """, [
    ('Sleep. But not with the ear', 'eyes_legion_you', """
     I dream about her. In the dream she is small, and she is riding on my back, and we are going very fast.
     My feet go. Everybody laughs. I do not mind.
     """),
], variants={
    "flags.dark_legion_outcome == 'bargained_with'": """
    Now it has gone away. Mostly. There is one night when it will come back, and they leave all the doors open. I do not agree with this. Nobody asked me.
    But there are big fires again. A man dropped a sausage. It was the best day.
    My man still says her name, in the night. He says it to the ceiling. So I get up on the bed. I am not allowed on the bed. He moves over.
    Every evening I go and sit at the end of the lane. I sit until it is dark. Then I go in, and look after Da. Then the next day I do it again.
    People say, poor old thing. She is still waiting. They do not understand.
    It is not sad, waiting. You only have to know who for.
    Tonight there is rain. My man has put the light on the sill. The one with the good hands is here, the one who helped us. There is a hand on my head. The fire is warm all down one side.
    I put my chin on a foot. I keep one ear up.
    You never know.
    """,
})

back('eyes_legion_you', 'eyes_legion', 'event7_survival_coda', """
    You have come back to the Lamb and Latch, because it is as near to home as you have. There is a dog asleep on your foot. She is running in her sleep. One ear is standing straight up.
    @Bram: She does that. She sits at the end of the lane every night, till dark. I tell her. I say, old girl, there is nobody coming.
    He looks at the window when he says it. He has put a light in it.
    You have a moment. It is only a small one. The fire is good. The bread is good. Nobody, for once, is dying. You stop, and you hold on to it.
    What have you learned from all this dark?
    """, [
    ('now', 'This. Right now. This is the good part, and I nearly missed it',
     """
     You had thought it would come later, with trumpets, when everything was finished. And here it is. It is on your foot, and it smells of wet dog.
     You look round at all of it, slowly, like someone packing a bag.
     """, 'Learned from an old dog to notice the good part'),
    ('loyal', 'She did not know what it was. She only knew not to leave',
     """
     Nor did you, most of the time. You never had a plan. You think about it, and all you ever really did was not go home.
     It turns out to have been enough.
     """, 'Learned from an old dog not to leave when it is dark'),
    ('attention', 'The thing at the door had her voice. It did not know her breakfast',
     """
     It could copy a face, and a word, and a cry. It could not copy the small things, because it had never cared to look.
     That was all that saved them. Porridge, and salt, and somebody who had noticed.
     """, 'Learned at the Lamb and Latch that love is paying attention'),
])

# -------------------------------------------------- the boy at the fire

scene('fire_rafe', """
    That night there is somebody else's fire beside the road, and one boy at it.
    He is sixteen or so. He has a soldier's coat, and he has cut the badge off it. He jumps up when he hears you, and grabs a stick, and then he sees your face and does not know what to do with the stick.
    @Rafe: I have not got anything. You can look.
    You sit down. After a while, so does he.
    It comes out in bits. His name is Rafe. He ran. There was a day on the coast when it was all smoke and noise, and his friend was next to him, and then his friend was not. And his legs ran. He did not tell them to.
    @Rafe: Everybody says that you were there. At all of it. The road, and the war, and the dragon, and everything. And you just keep going.
    He wipes his nose on his sleeve. He is trying very hard to sound as if it does not matter.
    @Rafe: How? I am not being clever. I really want to know. How do you keep going?
    """, [])

ADVICE = {
    'share': ('Because I stopped doing it alone. Here. Eat', """
     You break your bread and give him the bigger half. You tell him about a village with one onion each, and a pot, and a fiddle.
     He eats as if he had forgotten how. Halfway through, he stops, tears what is left in two, and holds out a piece to you.
     """),
    'ask': ('I ask for help. I am bad at it. I do it anyway', """
     @Rafe: From who?
     You say, from whoever is there. You say, look at what you just did. You asked a stranger.
     He thinks about that. His shoulders come down about an inch.
     """),
    'small': ('I do not do all of it. I do the next bit', """
     @Rafe: What is my next bit?
     You look at the fire. It is nearly out. You say, that is.
     He gets up and finds some wood. When he sits down again he is a little less grey.
     """),
    'other_side': ('I remember that they are frightened too', """
     He is quiet for a long time.
     @Rafe: There was one of them. He was right in front of me. He looked as if he was going to be sick. I have not told anybody that. I thought it was only me.
     You say, it is never only you.
     """),
    'speak_early': ('I say things out loud before they grow. You just did it', """
     @Rafe: It does not feel better.
     You say, give it a minute.
     He gives it a minute. He tells you his friend's name. It was Col. He tells you what Col was like. Then he tells you some more.
     """),
    'anger': ('I let myself be angry. Then I put it down, and look at the map', """
     @Rafe: I am so angry. I am angry at everybody. I am angry at Col.
     You say, good. That means that you are awake. Now. Where do you want to go?
     He opens his mouth, and shuts it. Nobody had asked him that part.
     """),
    'say_it': ('I tell people that I love them. While they can hear it', """
     @Rafe: I never told him. Col. You do not say that. You punch each other on the arm.
     You say, how often did you punch him on the arm?
     He starts to laugh, and it breaks in the middle.
     @Rafe: All the time.
     Then he knew, you say.
     """),
    'cost': ('I ask what a thing will cost, and who pays. Then I choose', """
     @Rafe: Nobody told us what it would cost.
     You say, no. They never do. So you will have to be the one who asks.
     He nods slowly. You can see him putting it away somewhere safe.
     """),
    'grief': ('It hurts because you loved him. Give that somewhere to go', """
     @Rafe: Where?
     You tell him about a woman in the north who had one supper too many, and gave it to the man at the door.
     He looks at the fire. After a bit, he says that Col had a mother, and she lives in Marl, and somebody ought to go.
     """),
    'doubt': ('I do not know. I am not sure of much. I find it helps', """
     It is so far from what he expected that he laughs out loud.
     @Rafe: You are not sure?
     You say, the ones who were sure did the most harm. You can be frightened, and not know, and still be kind. Try it. It is lighter.
     """),
    'forgive': ('I put things down. You could start with that day', """
     @Rafe: I ran away.
     You say, yes. It happened. You do not have to say that it was all right. You only have to stop carrying it up every hill.
     He does not put it down. You did not think he would, not tonight. But you see him look at it, and see how big it is, and how tired he is.
     """),
    'differ': ('I keep people. Even the ones who are wrong', """
     @Rafe: My brother stayed. He will say that I am a coward.
     You say, he might. You tell him about an old man who was angry for twenty years, and swept a step every morning so that his enemy would not slip.
     @Rafe: He would, too. My brother. He would shout at me, and then he would give me his coat.
     """),
    'ask_why': ('I ask why. Why did your legs run?', """
     @Rafe: Because I am a coward.
     You say, that is a name. It is not a why.
     He pulls at the grass. It takes him a long time.
     @Rafe: Because I wanted to live.
     You say, well, then. That does not sound so terrible, does it?
     """),
    'guard': ('I look for what is worth guarding, and I stand in front of it', """
     @Rafe: I have not got anything.
     You say, who is at home?
     @Rafe: My sisters. There are four of them. They are awful.
     He is smiling when he says it. He hears himself, and he stops, and looks north-east, where home is.
     """),
    'taken': ('I give back what is not mine. That guilt might not be yours', """
     @Rafe: What do you mean?
     You say, you are carrying his death. Did you kill him?
     @Rafe: No.
     Then it belongs to somebody else, you say. Put it back where you found it.
     """),
    'stay_close': ('I do not know. But I will sit here with you', """
     So that is what you do. You do not say anything clever. You put another branch on the fire.
     Some time after midnight he starts to shake, and you move over, until your shoulder is against his. Neither of you mentions it.
     In the morning he looks about sixteen. The night before, he had looked about fifty.
     """),
    'rest': ('I stop. When did you last sleep?', """
     @Rafe: I do not know. When I shut my eyes, it is there.
     You say, then shut them, and I will watch the road.
     He says that he will not be able to. He is asleep before he has finished saying it. You watch the road. It is a quiet road. It is one of the best things you do all year.
     """),
    'limits': ('I lost people too. I did everything right, and I lost them', """
     He stares at you.
     @Rafe: You did?
     You tell him some names. It takes a while.
     @Rafe: I thought that if I had stayed. If I had only stayed, and done it right.
     You say, I know. I thought so too. He puts his face down on his knees, and cries, and it sounds like something letting go.
     """),
    'mask': ('I am frightened all the time. Look', """
     You hold out your hand over the fire, flat. It is not steady. It has not been steady for a year.
     He looks at it for a long time. Then he holds out his own, next to it. They shake at slightly different speeds.
     @Rafe: Huh.
     It is the best conversation you have had in weeks.
     """),
    'chair': ('People needed things. So I got up. It is only a job', """
     @Rafe: That is all?
     You say, that is all. Nobody chose me. There was a bucket, and somebody had to carry it.
     He looks at your water bucket. It is empty. He gets up, without being asked, and goes down to the stream.
     """),
    'quiet': ('Tell me about it. All of it. I am listening', """
     @Rafe: It is boring.
     You say, I have all night.
     He starts badly. He goes back, and starts again. You do not say anything. You only listen, with your whole face. By the time the moon is down, he has told it all the way to the end, and he looks as if he had put down a cart.
     """),
    'stranger': ('Nobody runs for fun. You ran from something real', """
     He had been waiting for you to shout. You see him wait for it, and wait, and then slowly work out that it is not coming.
     @Rafe: They will hang me.
     You say, they are not here. I am. Do you like onions?
     """),
    'home': ('There are people who would notice if I was gone. Who counts you?', """
     @Rafe: My mam. She counts us every night. She does it on her fingers. There are five of us, so it is exactly one hand.
     He looks down at his own hand. He folds in the thumb.
     He sits there looking at it, four fingers and a gap. Then he gets up and starts to look for his boots.
     """),
    'boundary': ('I learned to say no. You were allowed to say no', """
     @Rafe: They said it was my duty.
     You say, perhaps it was. And perhaps you were sixteen. You can love your home, and still tell it no.
     He breathes out. It sounds as though he had been holding it since the coast.
     """),
}
GOODBYE = """
     In the morning he goes one way, and you go the other. He turns round twice to wave.
     """
rafe = scenes[-1]
for n, (lesson, (label, after)) in enumerate(ADVICE.items()):
    rafe['choices'].append({
        'id': f'fire_rafe_{lesson}',
        'label': f'"{label}."' if label[-1] not in '?.' else f'"{label}"',
        'condition': f'lesson.{lesson} == true',
        'outcomeSuccessNode': 'event6_coda',
        'effects': {
            'world_flags.met_rafe': True,
            'world_flags.taught_lesson': lesson,
            'world_flags.rafe_taught': True,
            'reputation.honor': 1,
            'run_history': 'Told a runaway boy at a fire how to keep going',
        },
        'aftermath': tidy(after + GOODBYE),
    })
rafe['choices'].append({
    'id': 'fire_rafe_none',
    'label': 'Tell him the truth: you do not know',
    'outcomeSuccessNode': 'event6_coda',
    'effects': {
        'world_flags.met_rafe': True,
        'run_history': 'Told a runaway boy at a fire that nobody knows',
    },
    'aftermath': tidy("""
     He nods. He does not look surprised.
     @Rafe: Thanks for not making something up.
     He shares his fire with you all the same. In the morning he is gone, and he has left you the drier blanket.
     """),
})

# ------------------------------------------------ what became of the boy

scene('rafe_letter', """
    A letter catches up with you on the road back to the Cross. It has been in the rain, and in several pockets. The spelling is terrible.
    @Rafe's Letter: I hope this is the right person. I described you to the carter.
    @Rafe's Letter: I went home. My brother shouted at me for an hour, and then he would not let go of me. I went to see Col's mam. That was the worst day. I go every week now. I do her wood.
    @Rafe's Letter: When the cold came, and the knocking, everybody in our lane was screaming. And I was so scared. And I thought about what you told me.
    _{lesson}_
    @Rafe's Letter: So I said it. I just said it out loud, to all of them. It was not even mine. But it worked. There are thirty-one people in our lane, and there are still thirty-one.
    @Rafe's Letter: I thought that you would like to know the number.
    You read it standing in the middle of the road. A cart has to go round you.
    """, [
    ('Fold it up small, and keep it over your heart', 'event7_survival_coda', """
     You have been given silver for things, and once or twice a medal. You could not tell anybody where those are now.
     """, {'world_flags.rafe_answered': True,
           'run_history': 'Had a letter from a boy named Rafe: thirty-one people, all alive'}),
    ('Read the number out loud to the road', 'event7_survival_coda', """
     Thirty-one! you shout. A crow gets up out of the hedge. The carter looks back, and then, not knowing why, he takes off his hat and waves it.
     """, {'world_flags.rafe_answered': True,
           'run_history': 'Had a letter from a boy named Rafe: thirty-one people, all alive'}),
])

scene('rafe_walks', """
    There is a boy waiting at the barn door. No. He is not a boy now. He has a coat with a new badge sewn on it, very badly.
    @Rafe: I heard that you were going in. I have come to go with you.
    You say, you ran away once.
    @Rafe: I did. I was good at it, too.
    His hands are shaking. He holds them up to show you, and he grins. Behind him there is a brother, and four awful sisters, and a woman from Marl who has nobody left, and most of a lane.
    @Rafe: I told them what you told me. I say it to them every morning. It has got us this far.
    _{lesson}_
    He says it as if it were very old. As if everybody had always known it.
    You had thought it was only a thing you said to a boy at a fire, one night, because he was crying.
    """, [
    ('Straighten his badge', 'event8_walk', """
     It will not go straight. It is sewn on straight, and it is the coat that is crooked. You leave your hand on his shoulder for a moment longer than you need to.
     """, {'world_flags.rafe_answered': True,
           'run_history': 'Rafe, who once ran, came back to walk into the dark'}),
    ('"Stay near me."', 'event8_walk', """
     @Rafe: That is what I came to say to you.
     """, {'world_flags.rafe_answered': True,
           'run_history': 'Rafe, who once ran, came back to walk into the dark'}),
])

OUT.write_text(json.dumps(scenes, ensure_ascii=False, indent=2) + '\n')
print(len(scenes), 'scenes,', sum(len(s['narrative'].split()) for s in scenes), 'words')

# ------------------------------------------- the doors in from the story

DOORS = {
    'chapter1_harvest_end': {'flags.eyes_harvest == false': 'eyes_harvest'},
    'event1_coda': {'flags.eyes_road == false': 'eyes_road'},
    'event2_coda': {'flags.eyes_war == false': 'eyes_war'},
    'event3_coda': {'flags.eyes_temple == false': 'eyes_temple'},
    'dragon_coda': {'flags.eyes_dragon == false': 'eyes_dragon'},
    'event4_coda': {'flags.eyes_plague == false': 'eyes_plague'},
    'event5_coda': {'flags.eyes_crown == false': 'eyes_crown'},
    'event6_coda': {'flags.eyes_ships == false': 'eyes_ships',
                    'flags.met_rafe == false': 'fire_rafe'},
    'event7_survival_coda': {
        'flags.eyes_legion == false && flags.rafe_answered == false && flags.rafe_taught == true': 'rafe_letter',
        'flags.eyes_legion == false': 'eyes_legion'},
    'event8_walk': {
        'flags.rafe_answered == false && flags.rafe_taught == true': 'rafe_walks'},
}

SCENES = OUT.parent
for path in sorted(SCENES.glob('*.json')):
    raw = path.read_text()
    data = json.loads(raw)
    hit = False
    for s in data:
        if s['sceneId'] in DOORS:
            s['redirects'] = DOORS[s['sceneId']]
            hit = True
    if hit:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
