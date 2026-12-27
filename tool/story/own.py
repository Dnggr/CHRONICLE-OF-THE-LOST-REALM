#!/usr/bin/env python3
"""Writes assets/scenes/unfinished_business.json.

Every origin begins with something left undone: an oath, a crack in a
tunnel, a name somebody else gave you. Late in the road it comes to be
finished. Nine short chapters, one for each origin, four pages each:

    own_X          somebody comes for you
    own_X_choice   what is asked, which has no clean answer
    own_X_a / _b   what came of it

Both ways out are worth having and both cost something. No page says which
was right. The dice here ask for what the rest of the story asks for least:
strength, wits and staying power.

Plain on purpose: short words, short sentences, one thought at a time.
Run: python3 tool/story/own.py
"""
import json
import pathlib

OUT = pathlib.Path(__file__).parents[2] / 'assets/scenes/unfinished_business.json'
ROAD = 'road_crossroads'
scenes = []


def tidy(text):
    """One line per paragraph; a blank line between them."""
    return '\n\n'.join(p.strip() for p in text.strip().split('\n') if p.strip())


def scene(id, text, choices):
    s = {'sceneId': id, 'arcId': 'unfinished_business', 'illustrationId': None,
         'narrative': tidy(text), 'choices': []}
    for n, c in enumerate(choices):
        label, to, after, effects = c[:4]
        out = {'id': f'{id}_{n + 1}', 'label': label}
        if len(c) > 4:
            out.update(c[4])
        out.update({'aftermath': tidy(after), 'outcomeSuccessNode': to, 'effects': effects})
        s['choices'].append(out)
    scenes.append(s)


def check(attribute, dc, fail, aftermath):
    return {'requiredAttribute': attribute, 'difficultyClass': dc,
            'outcomeFailNode': fail, 'aftermathFailure': tidy(aftermath)}


def end(which, attribute, history, **more):
    return {'health': 10, f'attributes.{attribute}': 1, 'world_flags.own_done': True,
            'world_flags.own_end': which, 'run_history': history,
            **{k.replace('__', '.'): v for k, v in more.items()}}


# ------------------------------------------------------------------- elf

scene('own_elf', """
Sael is standing at the well, in the open, in daylight. You have never once seen her stand where people could look at her.
The carters are being very polite about it. One has offered her a turnip.
@Sael: The council has voted. They mean to shut the grove. The paths turned, the moss grown over. A hundred years. Nobody in and nobody out, until the lowlands have finished dying.
@Sael: Eight stones have said yes. The ninth is our house's. It is mine to answer for, and I told them I would not answer without you.
She turns the turnip over in her hands. She does not know what it is for.
@Sael: Eleven winters ago I voted to wait and see. I should like not to do it twice by myself.
""", [
    ('Ask her what she would say, if you did not come', 'own_elf_choice', """
@Sael: Yes.
She says it at once. Then she looks at the turnip.
@Sael: That is why I came.
""", {'run_history': 'Was fetched home by an aunt who did not trust her own answer'}),
    ('Bite the turnip and hand it back. "Like that. Now, walk"', 'own_elf_choice', """
She bites it. You watch four hundred years of good manners go across her face.
@Sael: They eat this on purpose?
All winter, you say. She takes another bite, and keeps it, and you walk.
""", {'run_history': 'Taught an aunt to eat a turnip', 'reputation.commonfolk': 1}),
])

scene('own_elf_choice', """
You smell the smoke before you see the stones. Cooking smoke. There are people camped all along the boundary.
There are sixty or so. Reed people, mostly. The river tasted wrong and they walked uphill until it did not. They have put their blankets down exactly one pace short of the ninth stone. Nobody told them to. They only thought it would be rude.
The elders stand on the other side, in grey. Ithar speaks for them. He taught you your letters.
@Ithar: They will bring the sickness. They will certainly bring grief. We have not dug a grave in ninety years. I do not know that we remember how.
@Ithar: We are not cruel. If we shut the grove, it lives. There will be somebody left to remember them properly.
A child looks up from a blanket. You know that child. There was a paper boat.
Nine stones, and every face on both sides of them turned to you.
""", [
    ('Put your hand on the stone. "No. It stays open"', 'own_elf_one', """
You had meant to say more. There turns out not to be any more.
Sael puts her hand down beside yours. It is not steady. The moss under it is very old and very soft.
@Sael: The ninth house says no.
""", {'reputation.commonfolk': 2}),
    ('Put your hand on the stone. "Yes. Shut it. Somebody should last"', 'own_elf_two', """
It is a true thing that you say, and it is a hard one. You do not look at the blankets.
Ithar bows to you. It is the deepest bow you have ever been given, and you would like to give it back.
""", {}),
    ('Pull the moss off the three oldest stones, and read them', 'own_elf_one', """
Nobody has read those three in living memory, and that is a long memory. The old letters are cut deep. You go slowly. You read them aloud.
They are not a wall. They were never a wall. _Here is where to call from. Somebody will come._
It says it three times, for three different peoples. Ithar reads it over your shoulder, moving his lips. Then he sits down on the grass.
""", {'reputation.honor': 1, 'run_history': 'Read three treaty stones that nobody had read in living memory'},
     check('intelligence', 11, 'own_elf_two', """
The old letters are cut deep, but the tongue has moved since. You have the first line, and half the second. Then you say a word you are not sure of, and Ithar says it again, gently, the right way. It means _boundary._
That is the trouble with old stones. You do not get to choose what they say.
He puts his own hand on the ninth. Nobody stops him.
""")),
])

scene('own_elf_one', """
They come in between the stones with their shoes in their hands, as if it were somebody's clean floor.
Two of them are already ill. One is an old man who mended nets. He lasts four days, and he spends most of them telling an elder about eels.
Then somebody has to dig.
It is Ithar who does it. He holds the spade wrong. The reed-child shows him where the foot goes.
@Ithar: It is very hard work.
@Child: You get used to it. You can sing.
So the first grave in ninety years is dug to a skipping song. When it is done, he stands there with earth on his sleeves, crying, and he looks more like a living person than you have ever seen him look.
@Ithar: I had forgotten that it was _for_ something.
""", [
    ('Take a turn with the spade', ROAD, """
There is a way of breathing that goes with it. You had forgotten that you knew.
Sael walks you back as far as the last stone. It has a wet stocking drying on it. She looks at the stocking for some time.
@Sael: Leave it.
""", end('open', 'intelligence', 'Kept the elven grove open, and helped to dig its first grave in ninety years', reputation__commonfolk=1)),
    ('Ask the child what the song is now', ROAD, """
There are eleven verses. The eel man is in the last one. He has been dead for an hour.
You stand at the edge of the grove and learn it, all of it, with an elder on each side of you getting the actions wrong.
""", end('open', 'intelligence', 'Kept the elven grove open, and learned the verse about the eel man', reputation__honor=1)),
])

scene('own_elf_two', """
It is quiet when it happens. The path only seems to lose interest. It bends where it did not bend. The moss closes over the ninth stone like an eye.
You are outside it. You had expected that. You had not expected Sael.
She is standing on the wrong side with her basket on her arm, looking at the place where the way in was.
@Sael: The house has voted. Nobody said the house had to be home.
She turns round. There are sixty people on blankets, looking at her.
@Sael: There is a dry valley two days west, with a spring in it. My grandmother kept goats there. It will be full of nettles. Can any of you cook nettles?
A great many hands go up.
The grove will live. You did that. And here on the grass is what it cost, folding its blankets, and asking her what goats are like.
""", [
    ('Carry the smallest one as far as the valley', ROAD, """
The spring is where she said. The nettles are too.
By dark there are eleven fires. Sael has been given a bowl and has been told, by somebody's grandmother, to sit. She looks across at you with her eyebrows right up.
She has sat.
""", end('shut', 'constitution', 'Let the elven grove close, and carried a child to the valley that was left', reputation__commonfolk=1)),
    ('Stay behind a while, with your hand where the stone was', ROAD, """
It is only moss, and a slope, and some birds. If you had not been born there you would walk straight past.
You say goodbye to it in the old speech. It takes a long time, in the old speech. When you look up, Sael has waited for you.
""", end('shut', 'wisdom', 'Let the elven grove close, to keep it, and said goodbye from the outside')),
])

# ----------------------------------------------------------------- dwarf

scene('own_dwarf', """
Odrin is back. His arm is out of the sling. He has run the last part of it, and has to hold on to the well.
@Odrin: They want to open the third gallery. The bad one. The one that fell on me.
He gets his breath.
@Odrin: Two hundred families eat off that gallery. There's been nothing since it shut. My mother's boiling bones we've boiled. So they shored it up, and they want it open by the new moon, and the law says a master smith has to put a mark on it first. To say that it's sound.
@Odrin: They asked me. I'm nineteen. I said I didn't think it was. They said I would say that.
He looks at your hands, the way he did the first time.
@Odrin: They'll take yours, though.
""", [
    ('Ask him what he heard, down there', 'own_dwarf_choice', """
@Odrin: Nothing. That's what I don't like. It used to talk all day.
You start putting your tools in the bag.
""", {'run_history': 'Went home to a mountain that had gone quiet'}),
    ('Tell him that he was right to say it', 'own_dwarf_choice', """
He goes red. He looks at the ground, and at the well, and at a passing hen.
@Odrin: They laughed.
They laughed at me too, you say, when I was nineteen. Then you tell him about the roof.
""", {'run_history': 'Believed a nineteen-year-old about a tunnel', 'reputation.honor': 1}),
])

scene('own_dwarf_choice', """
There are three hundred people on the stair, and nobody is saying anything. It is a way that dwarves have of shouting.
The shift-boss is called Gerta. She has a hammer in one hand and a piece of chalk in the other, and she holds out the chalk.
@Gerta: New props every four feet. Good oak. I set them myself. I've two boys on that shift, so don't think that I'd not look.
You go in with a lamp. It is good work. It is very good work. You tap the wall three times with your knuckles, as your mother did.
It does not say no. It does not say anything at all. Behind all that good oak, something has stopped answering.
You come out. You have no proof. You have a feeling in the bones of your hand. There are children sitting on the bottom step with their bowls already in their laps, because somebody told them that it would be today.
@Gerta: Well? Is it sound?
""", [
    ('Give back the chalk. "I will not mark it"', 'own_dwarf_two', """
A sound goes up the stair, step by step, like water going the wrong way.
@Gerta: On what grounds?
You tell her the truth. A feeling. She looks at you for so long that the lamp starts to smoke.
@Gerta: Then say that to them. Not to me.
So you do. You say it to the bowls.
""", {'reputation.honor': 1}),
    ('Go in behind the props, and do not come out until you find it', 'own_dwarf_one', """
It is a crawl as wide as your shoulders, and then it is not. You go in on your side. You go by touch. After three hours you cannot feel your feet, and after five you stop minding.
At seven hours your hand goes into cold water. A whole seam of it, as high as a house, sitting behind the wall and waiting, with nothing holding it back but clay.
_There_ you are, you say to it.
""", {'run_history': 'Lay seven hours in a crawl to find out why a mountain had gone quiet'},
     check('constitution', 11, 'own_dwarf_two', """
It is a crawl as wide as your shoulders, and then it is not. You last four hours. Then your chest will not go all the way out any more, and there are lights in the dark that are not lamps.
They pull you out by the boots. You did not find it. You only know that it is there, and that is what you had when you went in.
You cannot hold the chalk. You could not make the mark if you wanted to.
""")),
    ('Make your mark. Then go in, alone, and stand under it for the first shift (-15 Health)', 'own_dwarf_one', """
@Gerta: Alone? What for?
You say that a mark ought to have somebody standing under it.
It takes nine hours. Then one of those good oak props says, very quietly, _tick._ You are looking straight at it, because you have been looking at nothing else since breakfast. You get your lamp to the crack behind it, and see it shine, and it is water. A whole seam. You go up that stair a good deal faster than you came down it. Not all of you gets out from under the first stones in time.
""", {'health': -15, 'run_history': 'Put a mark on a tunnel, and then stood under it alone'}),
])

scene('own_dwarf_one', """
It takes nine days to let the water out. They cut a drain as thick as your wrist, and it runs, and runs, down the old stair and out at the foot of the mountain. In the lowlands somebody gets a new stream and never finds out why.
On the tenth day the wall begins to talk. It grumbles. It clicks. Three hundred dwarves stand on the stair and listen to it, with their caps off, like people hearing an old uncle complain.
@Gerta: _That's_ sound.
She gives the chalk to Odrin.
He looks at you. You look at the ceiling. He makes his mark on the lintel. It is a bit crooked, and he makes it too big, and nobody laughs.
There were forty on that shift, and there would have been forty the next day, and the day after. It would have let go on the third day, you think. Perhaps the fourth. You do not say so. You see that Gerta has done the same sum. She has sat down on the step, between her two boys, with a hand on each of them.
""", [
    ('Tap the lintel three times on your way out', ROAD, """
It is cold. You wait for a moment, with your knuckles against it.
From somewhere a long way in, behind the rock, three knocks come back. It is only the pipes. You tap once more, to be polite.
""", end('mended', 'constitution', 'Found the water behind the third gallery, and heard the mountain start to talk again', reputation__honor=1)),
    ('Stay for the bowls being filled', ROAD, """
It is barley, with something in it. You are given the first one, and you give it to the smallest person on the step. She has clearly been told to say no. She does, once.
Then you all sit there and eat, under a great deal of rock, with nobody looking up.
""", end('mended', 'constitution', 'Found the water behind the third gallery, and ate with the people it would have fallen on', reputation__commonfolk=1)),
])

scene('own_dwarf_two', """
So it stays shut, and it is a bad winter.
They do not thank you. A woman puts her bowl down at your feet, empty, quite gently, and goes back up the stair. That is the worst one.
You do not leave. You had thought about it. You go to the far side of the mountain with Odrin and eleven others, and start a new way in, by hand, through rock that says what it thinks.
In the seventh week you are sitting with your back to the wall, eating soup made out of a belt. The floor jumps. There is a noise that you feel in your teeth. It goes on for a long time.
Afterwards nobody speaks. All of you know where it came from.
@Gerta: That's the day shift.
She means that it would have been. It is the middle of the morning. She has her hand over her mouth.
@Gerta: That would have been the day shift.
There is still not enough to eat. It does not change that. But there are three hundred people on the stair that night, and every one of them is there to be hungry.
""", [
    ('Find the woman, and give her back her bowl', ROAD, """
You have washed it. She takes it, and looks into it, as though there might be something there.
@Woman: I told my sister you were a coward.
You say that you had wondered about it yourself.
She does not laugh. But she breaks what she has in half.
""", end('shut', 'strength', 'Would not mark a tunnel safe, and was hated for it until the morning it fell', reputation__honor=2)),
    ('Go back to the new gallery. It will not dig itself', ROAD, """
You break through in the spring. Odrin goes first, because he is the thinnest. Then you hear him laughing, a long way in.
@Odrin: It's _loud_ in here!
""", end('shut', 'strength', 'Would not mark a tunnel safe, and dug another with the people who had cursed them for it', reputation__commonfolk=1)),
])

# --------------------------------------------------------------- vampire

scene('own_vampire', """
It is Tomas, on a carthorse much too big for him. He has ridden all night. He slides down it like somebody coming off a roof.
@Tomas: There's one in the mill. At Harrow's. One like you.
He says it quietly. He has learned to do that.
@Tomas: She's not much older than our Sella. She's up in the loft and she won't come down. Nobody's dead. There's a calf dead. But the men have gone to get lamp oil.
You can hear his heart, and the horse's. Under them, a long way off, you can almost hear another. It is not beating. It is only remembering how.
@Tomas: I thought, if somebody had come for you. When you were new.
Nobody had. You had never told him that.
""", [
    ('Get on the horse', 'own_vampire_choice', """
The horse does not like it. Tomas leans right down along its neck and talks into its ear. Whatever he says, it works.
""", {'run_history': 'Rode all night to a mill, because once nobody had come for them'}),
    ('Ask him what he is not saying', 'own_vampire_choice', """
@Tomas: She's crying. You can hear it from the yard. And they all just stood there, and pretended it was the wheel.
You are already looking for the stirrup.
""", {'run_history': 'Went to a mill where somebody was crying, and everyone had pretended not to hear', 'reputation.honor': 1}),
])

scene('own_vampire_choice', """
She is right at the back, behind the flour sacks. She has tied herself to the beam by both wrists. She did it with her own teeth. The knots are very good.
@Lise: Don't come up. I'll do it again. I didn't want to, and I did it, and it was only a _calf,_ and I didn't even stop when it.
She cannot finish. She is about nineteen. There is flour all over her, and two clean lines down through it.
@Lise: He said that he'd come back and tell me how it works. It's been five weeks.
Through the floor you can hear eleven men being brave at one another. You can smell the oil.
You were like this. It was a cellar, not a loft. You were there for eleven nights, and you came out of it the way you came out of it, because there was nobody to say that there was any other way.
""", [
    ('Sit down against the same beam, and stay until it passes', 'own_vampire_one', """
You tell the men three nights. You do not tell them why they should agree. You only stand in the door, and let them hear how quiet you are.
The first night she screams. The second night she asks you to do it, to end it, and is very reasonable. You are hungry too, by then. You say that you know. You go on saying it. On the third night she is asleep on your shoulder, and it is morning, and there is a stripe of sun on the boards. Neither of you has moved out of its way in time.
""", {'health': -5, 'run_history': 'Sat three nights in a mill loft with somebody new to the hunger'},
     check('constitution', 11, 'own_vampire_two', """
You tell the men three nights. You manage two.
It is catching, that kind of hunger. On the second night there are two of you listening to the hearts downstairs. When you find that you have begun to count them, you stand up.
There is no third night in you. There is a window, and a rope, and an hour before dawn.
""")),
    ('Go down to the men, take off your hood, and ask them for three nights', 'own_vampire_one', """
It goes very quiet. Somebody puts his lamp down, as if it were suddenly heavy.
You have never done this. Not in two hundred years. You say what you are. You say that you have eaten at the inn, and carried a boy home, and that there is one way for this to go where nobody burns.
@Miller: Three nights.
@Miller: My wife heard her crying. She's not slept.
He sends up a blanket. It is a stupid thing to send. You carry it up to her as if it were made of glass.
""", {'reputation.infamy': 1, 'reputation.honor': 1, 'run_history': 'Told eleven frightened men the truth about what they were'}),
    ('Cut the rope. "There is a road over the hills. Go now"', 'own_vampire_two', """
You cut her loose. She does not run. She stands there, rubbing her wrists, like a person who has been told that school is over.
@Lise: By myself?
""", {}),
])

scene('own_vampire_one', """
Then you teach her. There is a lot of it, and most of it is dull.
Stand downwind. Never the same farm twice in a month. Beasts, and only the old ones, and thank them. Leave money under the bucket. Learn to pretend to eat, because it makes people easy, and that is worth more than the truth at supper time.
@Lise: What if I get it wrong?
You will, you say. Then you go and find somebody, and say so, and you start again. That is all of it. There is no trick to it. I looked for one for a hundred years.
She thinks about it.
@Lise: Who did you go and find?
You hear yourself not answer.
In the yard the miller has tied up an old blind ewe, by herself, a long way from the others. He is looking hard at the sky. He would like it understood that he has only put her there for the air.
""", [
    ('Give her one of your two buttons', ROAD, """
You tell her what it is for. It is for looking for people.
She sews it on that evening, badly, on the inside of her sleeve, where she can get at it. She will be at the inn by the spring, washing pots for Sella. Sella has already said that she does not want to know.
""", end('kept', 'constitution', 'Stayed with somebody new to the hunger until it passed, and gave her a button', reputation__honor=1)),
    ('Answer her. "Nobody. So you come and find me"', ROAD, """
You had no idea that you were going to say it.
@Lise: How will I know where?
You tell her to ask along the road for somebody who never finishes their soup. It turns out that they all know. She finds you twice before midwinter. Once is only to say that nothing is wrong.
""", end('kept', 'constitution', 'Became, for somebody new to the hunger, the one that nobody had been for them', reputation__commonfolk=1)),
])

scene('own_vampire_two', """
You take her as far as the top of the first hill. You tell her what you can. It is the wrong length of time. It is too long for goodbye, and much too short for the rest.
Downwind. Old beasts. Money under the bucket. She says it back to you, to be sure that she has got it. She has a good head. That makes it worse.
@Lise: And if I'm by myself, and it gets bad?
Then you count something, you say. Anything. I count buttons.
She goes. She has a straight back, and a coat that is not hers. She looks round twice.
Behind you the mill goes up. There is nobody in it. Eleven men stand round it with their faces lit, and they are all so relieved that they have started to laugh.
You saved her. You are fairly sure of that. You stand there until it is only sparks. You had been given somebody else's first night to put right, and what you had to give her was directions.
""", [
    ('Ask along the road for her, every town, from now on', ROAD, """
At the third town there is a scratch on the well-post, low down, where you would only see it if you were looking. It is a little round shape, with four dots in it.
It is a button. She is counting.
You scratch another one beside it.
""", end('sent', 'dexterity', 'Got a new-made vampire away before the mill burned, and followed her marks along the road', reputation__honor=1)),
    ('Find out who made her, and left', ROAD, """
It takes you a week. He is not a monster. He is about forty, in a good coat, in a bad inn, and he starts to cry as soon as he sees what you are.
@Man in a Good Coat: I didn't know what to tell her. Nobody ever told me.
You had come a long way to be angry. You sit down across from him. You tell him which road she took.
""", end('sent', 'wisdom', 'Found the one who had made her and left, and sent him after her', reputation__honor=1)),
])

# ------------------------------------------------------------- mercenary

scene('own_mercenary', """
There are three men at the well in grey cloaks, and they have not sat down. The oldest has the broken wheel on his collar. You used to share a blanket with him. His name is Stoat, and it always was.
@Stoat: Captain wants you.
Your hand has gone to your side. He looks at it, and looks away, the way you would if somebody's shirt had come undone.
@Stoat: It's not that. He's done for. It's his chest. He's in a sheepfold up at Marl, and he won't have a priest. He said to say it exactly, so I will. He said, "Tell that one to come and eat."
Three knocks on the pot. Breakfast, and orders, and whoever would not eat. It was always you, the third one. He used to stand there and wait.
""", [
    ('Go. Do not ask what he wants', 'own_mercenary_choice', """
@Stoat: You're not going to ask?
He never asked you, you say. He just kept the bowl warm.
Stoat walks in front the whole way, so that you will not have to see his face.
""", {'run_history': 'Went to the old captain when he sent for them'}),
    ('Ask how many are left', 'own_mercenary_choice', """
@Stoat: Twenty. It was sixty when you went.
He tells you the names on the way up. You find that you still have all of them. You had thought that you had put them down somewhere.
""", {'run_history': 'Heard the names of forty men who had not lived as long as the company', 'reputation.honor': 1}),
])

scene('own_mercenary_choice', """
He is propped up against a wall with a sheepskin round him. He is much too small. He has a pay-book on his knees.
@Old Captain: You're late. It's gone cold.
There is a bowl. You eat it. He watches you until it is empty, and only then does he shut his eyes.
@Old Captain: There's a job. Lord Pellam wants the grain store burned at Tarrow, so that the price goes up. It's forty silver down. The lads'll do it. They're not bad. They've not been paid since the spring, and there's nobody to tell them not to.
@Old Captain: I'd tell them. I've not got the wind.
He pushes the pay-book at you, across the straw, with one finger.
@Old Captain: I taught you to count heads before rations. I saw your map, on that wall. You'd put the bakers down first. By name.
Outside, twenty men are standing about in the wet and not looking at the door. There is a chest on the cart. They have already lit the torches.
""", [
    ('Take the book. Go out, and say, "Fall in"', 'own_mercenary_one', """
You had not known if your voice would still do it.
It is raining. Twenty men drop what they are holding, and are in two lines before any of them has thought about it. Then they look at each other. Then they look at you.
_We are not burning any bread,_ you say.
Somebody at the back breathes out. You think it was all of them.
""", {'reputation.commonfolk': 1}),
    ('Read the pay-book. Somebody owes these men money', 'own_mercenary_two', """
It takes you an hour, by a wet candle. He wrote everything down. Every job, and every man, and what was promised, and by whom.
It is all one name. Nine years of it. It goes by a steward, and then by a cousin, but it is one purse. Pellam owes the Grey Vetch four hundred silver, and he is trying to buy a fire with forty.
You go out, and you read it to them. You read it slowly. By the bottom of the second page nobody is holding a torch. By the bottom of the fourth they have gone to fetch their money, and they have asked you for the loan of the book.
""", {'run_history': 'Read nine years of a pay-book by candle, and found out who had never paid'},
     check('intelligence', 11, 'own_mercenary_one', """
His hand is terrible, and the candle is wet, and there are nine years of it. The sums slide about. There is something there. You can feel that there is. You have not got it by the time that somebody outside says, _Well, are we going or not?_
So you shut the book. You go out with it under your arm. You have no figures. All you have is what your throat remembers.
_Fall in,_ you say.
""")),
    ('Pay them off yourself, and send them home (-20 Silver)', 'own_mercenary_two', """
A silver a man. It is an insult, really. You go down the line, and you put it in each hand, and say each name.
@Stoat: What's this for?
Going home, you say.
He looks at it. He is fifty-one. It has plainly never been put to him.
""", {'gold': -20, 'reputation.honor': 1, 'run_history': 'Paid twenty soldiers a silver each to go home'}, {'condition': 'gold >= 20'}),
])

scene('own_mercenary_one', """
He goes in the night, with the sheepskin over him. Stoat was with him. He says that the captain was counting. He got as far as nineteen, and stopped, and smiled, and said, _and one eating._
So now they are yours. You had not wanted a company. You had spent years getting away from one.
You march them to Tarrow, and nail the torches up over the grain store, where they will do some good. The people stay indoors. Then the baker sends her boy out with a tray, because it is raining, and because she is that sort of person, and twenty hard men stand there and do not know what to do with a bun.
You find them a pot.
Every morning, now, one of the Grey Vetch hits it three times. Once for breakfast. Once for orders, which are mostly about fences.
On the third you look along the line, to see who has not got a bowl.
""", [
    ('Take the third bowl over yourself, and wait', ROAD, """
It is a boy called Finch. He joined in the autumn. He says that he is not hungry.
You say nothing. You stand there and hold it. You have all morning.
After a while he takes it.
""", end('led', 'charisma', 'Took the Grey Vetch Company from a dying captain, and set it to guarding bread', reputation__commonfolk=2)),
    ('Give Stoat the pay-book, and the company, and go', ROAD, """
@Stoat: Me? I can't hardly read.
You only need to read the names, you say.
He holds it as if it might go off. When you look back from the gate he is walking down the line, with his finger on the page, saying them.
""", end('led', 'charisma', 'Turned the Grey Vetch Company round, and handed it to a man who knew all the names', reputation__honor=1)),
])

scene('own_mercenary_two', """
They go in ones and twos. There is no ceremony. Somebody says that his sister has a place near the coast, and that he might just see. Somebody else is good with horses. By dark it is a sheepfold with four people in it, then three.
Then it is you and him.
@Old Captain: Who's on watch?
Nobody, you say. They have gone home.
He is quiet for so long that you lean in to look.
@Old Captain: All of them?
All of them.
He begins to laugh. It hurts him, and he does it anyway.
@Old Captain: Thirty-one years. I never once got all of them home.
He goes a little before dawn. You close the pay-book. There is a line left at the bottom of the last page. You write down the date, and the number still owing, and the number is nought.
""", [
    ('Bury him with the badge on, facing the road', ROAD, """
You do it by yourself. It is stony ground. You hit the pot with the ladle, when it is done. Once, and twice.
You wait a while before the third. It rings right across the valley. Nobody comes. That is the good part.
""", end('home', 'strength', 'Sent the last of the Grey Vetch Company home, and buried its captain', reputation__honor=2)),
    ('Keep the pay-book', ROAD, """
It is mostly names. You had thought that it would feel heavier.
On the inside of the cover, in his terrible hand, is a list of who will not eat when they are frightened. There are nine of them. You are at the top. Beside it he has written, _wait._
""", end('home', 'wisdom', "Sent the last of the Grey Vetch Company home, and kept their captain's book", reputation__honor=1)),
])

# ------------------------------------------------------------------- orc

scene('own_orc', """
Kesh is sitting on the edge of the well with her boots off. There are nine riders with her, and every one of them is looking somewhere else. She has walked. You can tell by the feet.
@Kesh: You are thin.
She pulls one boot back on.
@Kesh: The great fire is lit. All the camps have come. They say that the lowlands have starved us with their taxes, and that there is a grain store at Tarrow with one old man on the door. Half of them want to ride. The other half want to be asked.
@Kesh: You swore you would come back with the truth. I have told them, every night for a year, to wait for you.
She pulls the other one on, and stands, and she is no taller than your chest. She used to be so tall.
@Kesh: I am tired of telling them. Come and do it.
""", [
    ('Ask her if she has been sleeping', 'own_orc_choice', """
Nine riders stop breathing.
Kesh looks at you. Then she picks up a clod of earth, and throws it at your head. It is a very good throw.
@Kesh: No.
She says it more quietly. Then she lets you carry her pack.
""", {'run_history': 'Asked Kesh whether she was sleeping, and had a clod thrown at them', 'reputation.honor': 1}),
    ('Ask her what she wants the truth to be', 'own_orc_choice', """
She does not answer for half a day. You are over the ford by then.
@Kesh: I want it to be somebody's fault.
A mile later she says something else, not really to you.
@Kesh: I think you are going to tell me that it is not.
""", {'run_history': 'Asked Kesh what she hoped to hear, before telling her'}),
])

scene('own_orc_choice', """
There are three thousand people round the fire, and a stone in front of it.
It is as big as a sheep. It is black with hands. This is the law of it: at the great fire you may say anything, to anyone, and nobody may answer you or raise a hand. But only for as long as you can hold the stone off the ground.
It is a good law. It makes people think about what matters.
You know what you have to say. You have carried it for a year. There was no enemy. There was a wet summer, and a bad law, and a frightened clerk, and a frightened captain. The lowlands are starving too. And in the spring Ashbound riders took two carts on the hill road, by night, and were sung about for it. The people in the houses that those carts were going to had already eaten the seed.
You have seen the houses.
Some of those riders are in the front row. One of them is grinning at you. He is your cousin.
""", [
    ('Pick up the stone, and say all of it', 'own_orc_one', """
You get it to your knees, and then your chest. You begin with the summer, because that is the easy part. By the clerk your arms are shaking. By the captain you cannot see.
You keep the carts until last. You say how many houses. You say what was on the tables. You look at your cousin while you say it, and you are crying, because it is so _heavy,_ and he is not grinning.
Then you put it down. You do not drop it. You put it down.
""", {'reputation.honor': 1, 'run_history': 'Held the speaking-stone of the Ashbound until the whole truth was told'},
     check('strength', 11, 'own_orc_two', """
You get it to your knees, and then your chest. You tell them about the summer. You tell them about the clerk, and the captain. It is going well. They are listening.
You take a breath, to begin on the carts, and your left hand opens. It simply opens. The stone comes down with a noise that you feel through your feet.
So that is all that you are allowed to say. You stand there with your mouth still open. Nobody else knows that there was any more.
Kesh does. She is looking at you.
""")),
    ('Ask Kesh to take the other side of it', 'own_orc_one', """
There is no law against it. Nobody had ever thought to make one.
She gets down off her place. She spits on her hands. She is seventy-four. The two of you pick it up between you, with your faces about a foot apart, and you tell it to her. All of it. The carts as well. You see it go in.
She does not let go of her side.
@Kesh: Go on.
""", {'reputation.commonfolk': 1, 'run_history': 'Told the Ashbound the truth with an old aunt holding up the other half of the stone'}),
    ('Pick it up, and tell them only the part that will keep them home', 'own_orc_two', """
You do not need long. A wet summer. A bad law, which is being mended. They are hungry too, and it is nobody's war.
It is all true. You put the stone down early. People begin to nod. You see shoulders come down, all round the fire.
Your cousin is still grinning. You look at the ground. Nobody asks you if there is any more.
""", {}),
])

scene('own_orc_one', """
Nobody may answer. That is the law. So for a while there is only the fire.
Then a boy says something. He is about eight, and does not know about the law.
@Boy: So who do we fight?
Nobody laughs. You think about it, because he has asked you properly.
Nobody, you say. I am sorry. I looked.
It is your cousin who gets up. He walks out into the ring in front of three thousand people. He puts his hands on the stone. He cannot lift it. He was never strong. He stays there, bent right over, with his arms round it.
@Your Cousin: I didn't know that there were _houses._
In the morning there are forty wagons on the south track. They have the open hand painted on the sides, still wet. It is salt-cakes and dried meat, and it is a good deal more than they can spare. He is driving the first one.
""", [
    ('Ride with him, and show him which doors', ROAD, """
You had thought that he would send in somebody else. He gets down at the first one. He takes his hat off. You wait by the wagon.
He is in there for a long time. When he comes out he has a child's drawing in his hand, and he does not say anything until the ford.
""", end('whole', 'strength', 'Brought the whole truth home to the Ashbound, and rode south beside forty wagons', reputation__commonfolk=2)),
    ('Stay by the fire with Kesh', ROAD, """
@Kesh: I had a brother.
You know, you say.
@Kesh: I told them that it was lowlanders. It was a fever. I was your age. I wanted it to be somebody.
She holds her hands out to the fire. They are open, both of them.
You sit there until she is asleep. She snores. You stay a bit longer, to be sure.
""", end('whole', 'strength', 'Brought the whole truth home to the Ashbound, and was told one in return', reputation__honor=1)),
])

scene('own_orc_two', """
They do not ride. That is what matters. By the third night the camps are breaking up, and people are quarrelling about goats, and it sounds like peace. It is peace.
Your cousin gives you a drink. He sings the song about the two carts. It has a good tune. Everybody knows the chorus. You know it.
Kesh walks you out as far as the last tent.
@Kesh: You left something out.
Yes, you say.
@Kesh: Is it bad?
Yes.
She nods. She looks back at the fires. There are so many of them, and all those people round them, not at war.
@Kesh: I would have left it out too. That is not a thing to be proud of. It is only so.
She puts the token in your palm, and closes your fingers on it. She does not say which way up.
@Kesh: You have paid half. I can wait for half. Eat something.
""", [
    ('Tell her. Only her', ROAD, """
You tell her, there in the dark. It takes about as long as it takes to lace a boot.
She does not move for a time. Then you hear her walk away, back to the fire, and you hear her tell them to stop singing.
She does not say why. She is Kesh. They stop.
""", end('half', 'wisdom', 'Told the Ashbound the half that kept the peace, and told Kesh the rest')),
    ('Go to the houses yourself, with whatever you can carry', ROAD, """
It is not much. It is what one back will take. You put it down at each door, and knock, and say who it is from. You say that they do not know that they sent it yet.
At the last house an old man looks at the salt-cake for some time.
@Old Man: But they will?
They will, you say. That is a promise as well. You seem to be collecting them.
""", end('half', 'constitution', 'Kept the peace with half the truth, and carried the other half to nine doors on their own back', reputation__commonfolk=2)),
])

# ----------------------------------------------------------------- demon

scene('own_demon', """
You know the keys before you see the man. It is the temple warden, from the gate. He is by himself. He has no guards, and he has taken his hat off, and he does not seem to know what to do with it.
@Warden: I need to ask you something, and I would like to do it properly. We have a man in the cells. Somebody found chalk under his bed. He's very old. He says that he has only ever once managed it. He says that he made _you._
The pendant does not get warm. It goes cold, right through to your back.
@Warden: They'll burn him on Friday. That's the law. There's another law, that nobody uses. It says that the one he wronged can come and speak first.
He turns the hat round.
@Warden: I thought that you should be asked. I don't think anyone ever has.
""", [
    ('"What do they call you? You have never said"', 'own_demon_choice', """
He looks quite startled.
@Warden: Anselm. My name's Anselm.
You tell him yours. He says that he knows. He wrote it down. He put it in the book under _Citizens,_ because there was no other page that seemed right.
""", {'run_history': "Learned a temple warden's name", 'reputation.honor': 1}),
    ('Say nothing. Go and fetch your coat', 'own_demon_choice', """
He walks beside you, not in front. It is raining a little. About halfway there he holds his hat over the pendant, to keep the wet off. He does not mention it, and neither do you.
""", {'run_history': 'Went to see the man who had made them'}),
])

scene('own_demon_choice', """
You had remembered him as tall.
He is sitting on a cot with a blanket round him. He has no teeth on one side. He looks up, and his whole face goes bright, like somebody seeing a kite.
@Summoner: Oh, look at you. You _lasted._
And then he says it. The first name. It is not really a name. It is a word that means _kneel._ He does not say it cruelly. It is only what he has always called you.
Your knees begin to bend. You watch them do it. It has been eleven years, and it is as if you had never left the circle.
@Summoner: There. You see, Warden? Good as the day I drew it.
The warden has his hand on his keys. He is looking at you, and he has gone white. He does not know what to do. It is not up to him.
""", [
    ('Stay on your feet', 'own_demon_one', """
It is not like pushing. It is like being very tired, and somebody showing you a bed. You think of a rain barrel. You think of somebody saying your name in the open air, in daylight, only because they wanted to know it. You think of bread.
Your left knee touches the stone. Then you get it up again. It takes, perhaps, a minute. It is the hardest thing that you have ever done, and it looks like a person standing in a room.
@Summoner: That's not how it goes.
No, you say.
""", {'run_history': 'Heard the first name, the one that means kneel, and stood'},
     check('constitution', 12, 'own_demon_two', """
You go down. Both knees, on the stone. You can hear your own breath.
And then there are other knees. The warden has got down beside you. He has done it badly, and all his keys have gone everywhere. He says your name. The third one. He says it into your ear, over and over, like a man talking to a horse in a fire, until you can hear it louder than the other.
Then the two of you get up. You need each other for it.
""")),
    ('"Warden. Say my name, please. The real one"', 'own_demon_two', """
He does not wait to be asked twice. He says it. He says it in his parade-ground voice, and it rings off all four walls. Somewhere down the passage, a prisoner says it back, just for the company.
You feel it take hold, like a hand under your elbow. You had chosen that name alone, so that nobody could ever use it on you. It had not come to you that somebody could use it _for_ you.
You straighten up.
""", {'reputation.honor': 1}),
])

scene('own_demon_one', """
He is only an old man. It is strange how long it takes to see. There is soup down his front.
You ask him why he did it. You had always thought that there would be a reason, and that it would be the size of what it did to you.
@Summoner: I was lonely. I'd seen it in a book.
He is not ashamed of it. He looks up at you, hopeful, as if you might have come to stay.
The warden waits. It is Wednesday. On Friday they will burn him, unless you say that they should not. Or you can say nothing at all. Nobody would blame you. You did not make the law. You did not make anything. You were what got made.
""", [
    ('"Let him live. Take away the chalk, and give him a cat"', ROAD, """
@Warden: A cat?
He was lonely, you say.
You do not forgive him. You want that to be clear. You say it to the warden, and then you say it to him. He nods. He has not really followed.
They put him in the almshouse by the south gate. It is a ginger cat, and it does not do one single thing that he tells it to. He writes to you about it. You do not answer. You do keep the letters.
""", end('spared', 'constitution', 'Stood up to the first name, and spoke for the life of the man who gave it', reputation__honor=2)),
    ('Say nothing. But go on Friday, and stand where he can see you', ROAD, """
You had thought that you would feel lighter. You do not feel much of anything.
He looks for you in the crowd, and he finds you. He is very frightened. He does not say the first name. He does not know what else to call you, and you see him looking for it.
So you tell him the third one. You say it across all those heads. He tries it. You see his mouth make the shape.
It was more than he had ever given you. You stay until the end, because somebody should.
""", end('witnessed', 'constitution', 'Stood up to the first name, and did not let the man who gave it die alone')),
])

scene('own_demon_two', """
@Summoner: Who told you that you could have _that_ one?
He is not angry. He is puzzled. He looks from you to the warden, and back, like somebody who has come home and found that the furniture has been moved.
Nobody told me, you say. I picked it.
He thinks about it. It is quite clear that this has never come into his head. He made a thing, and he gave it a word that would make it kneel, and another for when he was cross. It had not struck him that it was in there, being somebody.
@Summoner: Was it bad? In the circle?
It is such a small question. He really does want to know. And you find that you can tell him. You sit down on the other end of the cot, and you tell him, plainly, all of it, and it takes until the window is dark. The warden does not leave. He holds the lamp.
At the end the old man has his hand over his eyes.
@Summoner: I thought that you were like a sum. I thought that I had got it right.
""", [
    ('"Let him live. He should have time to think about it"', ROAD, """
@Warden: That's a mercy.
You are not at all sure that it is, you say.
They give him a room with a window, and no chalk. The warden goes on Sundays. He says that the old man has begun to ask people what they like to be called. He asks everybody. He asks them again the next week, in case it has changed.
""", end('spared', 'charisma', 'Told the man who made them what it had been like, and asked for his life', reputation__honor=1)),
    ('Leave it to the law, and leave the first name in the cell with him', ROAD, """
You get up. You say goodbye. You did not have to, and you wanted to know if you could.
In the street the warden says nothing for a while. Then he says your name, for no reason. He is only trying it out, in the ordinary way, as you might say it to somebody across a table.
You try to remember the first one. You know that there was one. It has gone, like a word in a language you once had to learn.
""", end('left', 'charisma', 'Told the man who made them what it had been like, and walked out without the first name', reputation__commonfolk=1)),
])

# -------------------------------------------------------------- civilian

scene('own_civilian', """
Your father is standing by the well with his hat in both hands.
He has never been further than the mill. You did not know that he had a travelling coat. It turns out to be his funeral coat, with the collar turned up.
@Father: Your mother's well. Everyone's well. It's not that.
He looks at the inn, and the carters, and the sky. There is so much of it.
@Father: It's Nera. The bailiff. The grain office shut, after the names got read, and they turned her off without a penny. She came back to us. I suppose there was nowhere else. And they've got her in the seed shed. They've had her there since Tuesday.
@Father: I don't like it. I said so. Nobody heard me. I've not got the voice for it.
He turns the hat right round.
@Father: You have, though.
""", [
    ('Tell him that you heard him', 'own_civilian_choice', """
He nods several times. He puts the hat on. He takes it off again.
@Father: It's a good long way, isn't it. The road.
You take his arm. You go slowly, and show him things.
""", {'run_history': "Went home, because their father had walked out into the world to ask"}),
    ('Ask him what he would do', 'own_civilian_choice', """
You do not think that anybody has ever asked him. He walks for a mile with it.
@Father: I'd want to know how she's keeping warm. I'd start there.
It is as good as anything that you have heard in any hall in this realm. You tell him so. He goes red all the way down into his collar.
""", {'run_history': 'Asked their father what he would do, and listened to the answer', 'reputation.commonfolk': 1}),
])

scene('own_civilian_choice', """
The whole village is in the yard. You have known every one of them all your life. You would never have known them by the look on their faces.
Nera is on an upturned bucket, by the seed bins. She has a cut lip. She is holding her ledger against her front with both arms, like a child with a doll. She does not look up.
@Joren: She put my mother's bed out in the rain. In _February._ I say she can have the same. Out on the road, tonight, in what she stands up in. We'll not lay a finger on her. We'll only do to her what she did.
It is starting to snow. It is very fair. That is what is wrong with it.
Your mother is by the gate, with a lamp. She is not saying anything. She is only holding it so that you can see.
""", [
    ('Go and stand next to the bucket', 'own_civilian_one', """
You do not make a speech. You go over, and you turn round, and there you are, facing them, with your shoulder against hers. She is shaking so hard that you can feel it in your teeth.
You look at Joren. He taught you to swim.
_I am cold,_ you say. _Can we do this indoors?_
It is a while before anybody moves. Then your father goes and opens the kitchen door, and the light comes out right across the snow.
""", {'reputation.honor': 1}),
    ('Ask Nera for the ledger, and read it out', 'own_civilian_one', """
She does not want to let go of it. You wait. Then you find the page, and you begin to add it up out loud, as your father used to with the seed.
It does not come out. The village is eleven silver short of what the Crown was paid. You do it again. It is every quarter. Every quarter, somebody has made up eleven silver, or nine, or fourteen, in very small coins.
You look at her boots. They are more hole than boot.
@Joren: What? What is it? What does it say?
You turn the book round, and you show him.
""", {'run_history': "Read a bailiff's ledger aloud, and found out who had been paying the difference"},
     check('intelligence', 10, 'own_civilian_two', """
She does not want to let go of it. You wait. You find the page, and you begin to read it out, and it is a mistake. It is only names, and sums, and _taken._ One cow. One bed. One clock. You can hear them remember every single one.
There was something else. There was a column down the side, in pencil, that you could not make out. You turn back to look for it, but Joren has already taken her by the arm.
""")),
    ('It was their winter, not yours. Let them decide', 'own_civilian_two', """
You were not here. You did not lie awake and listen for her knock. You look at your mother, and she looks back at you, and she does not help.
You step out of the way. It is only one step.
""", {'reputation.commonfolk': 1}),
])

scene('own_civilian_one', """
There are thirty people in the kitchen, and it was built for five. Nobody knows where to look. Your mother puts the good bowl down in front of Nera, the one with the blue line. It makes a small noise on the table.
@Aveline: Eat while it's hot.
Nera looks at the bowl. She puts her hand flat over her own mouth.
@Nera: I put it in for the ones I could. It wasn't enough. I couldn't do all of them, so I had to choose, and I used to choose at night. I had a list. Joren, I had you on it for March.
@Nera: And then it was February.
Nobody says that it is all right. It is not all right. Joren goes out, and you hear him in the yard, chopping wood that does not need to be chopped.
But he comes back in. It is a cold night. He puts a log on, and after a time he sits down, and it is at the same table.
""", [
    ('Ask who is good enough at sums to share out the seed', ROAD, """
Nobody says anything. Then your father clears his throat.
@Father: I know somebody who's never once been a penny out.
In the spring there is seed enough for every field but one, and everybody has the same. She has pinned it up on the mill door, so that anyone can check. Joren checks it every day. He has not yet found anything, and he is beginning to be annoyed.
""", end('stayed', 'intelligence', 'Stood beside the bailiff who had ruined half their village, and got her a place at the table', reputation__honor=1)),
    ('Go out and help Joren stack it', ROAD, """
He does not stop. You stack.
@Joren: I still hate her.
You know, you say.
@Joren: I just wanted it to be somebody else's turn.
You go on until there is wood enough for about two winters. Then you both stand there, steaming, and look in through the window. Nessa is showing her the cat.
""", end('stayed', 'strength', 'Brought a hated woman in out of the snow, and stacked wood with the man who hated her', reputation__commonfolk=1)),
])

scene('own_civilian_two', """
They open the gate. She goes through it. Nobody touches her, just as he said.
She has thin boots. She walks quite straight. The snow is coming down in big slow pieces, and it fills up her footprints one at a time, until it looks as though nobody has been there at all.
Nobody goes in. You would have thought that they would cheer.
@Joren: Well. That's that, then.
It does not sound like his voice.
Something goes past you, very fast, at about the height of your elbow. It is Nessa. She has got your father's funeral coat over her arm, and it is dragging in the snow, and she has the bowl with the blue line held flat against her front to stop it spilling.
@Nessa: She's not had her _supper!_
She is out of the gate before anyone can think of a reason. She has not stopped for her own boots. You hear her calling, further and further off.
Your mother has not lowered the lamp.
""", [
    ('Go after them both', ROAD, """
They are at the second milestone. Nera is sitting on it, in the coat, and she is eating. Nessa is holding on to a corner of the sleeve, in case.
@Nessa: I said that she could stay in my bed. I said it's all right, it's only until she's better.
You carry Nessa home. Nera walks behind, a good way back. When you come to the gate, it is open. Nobody has shut it. You do not ever find out who it was that did not.
""", end('put_out', 'constitution', 'Let the village put its bailiff out in the snow, and then went out after her', reputation__commonfolk=1)),
    ('Stay, and hold the lamp for your mother. Her arm is tired', ROAD, """
You stand there for an hour. One at a time, they come and stand there too. Joren is the last. Nobody says what it is that they are looking for.
Then there are two people coming up the road. One is small, and she is talking. You can hear her from here.
@Aveline: There. I thought she might.
You had wondered, all your life, where you got it from. You had thought that it was yours.
""", end('put_out', 'wisdom', 'Stood at a gate with a whole village, waiting for the woman they had sent away', reputation__commonfolk=1)),
])

# ----------------------------------------------------------------- royal

scene('own_royal', """
There is a woman coming across the grass with a handcart. She has very red hands. It takes her three goes to get it over the rut.
You know her. You had to be told her name once.
@Hanne: Your Highness. I'm glad it's you. I didn't know who else.
On the cart there are four flour bins, from the palace kitchen, with the lids tied down.
@Hanne: It's the petitions. From when your father was. They used to come down to me with the ashes. I was meant to burn them.
She wipes her hands down her front.
@Hanne: I can't read, see. So I didn't know which ones mattered. I thought, if I burn one, it'll be that one. So I didn't burn any. It's nine years. I kept them under the flour.
""", [
    ('Lift down the first bin, and thank her', 'own_royal_choice', """
You say it properly. You use her whole name. You have to ask her what it is.
@Hanne: Hanne Orchard. Nobody's ever.
She does not finish. She helps you with the string.
""", {'run_history': "Learned a scullery maid's other name", 'reputation.commonfolk': 1}),
    ('Ask her why she did not give them to somebody sooner', 'own_royal_choice', """
@Hanne: Who?
She is not being clever. She stands there and waits, in case you know.
You go through it in your head, every face at that court, one by one. It takes some time. Then you help her with the string.
""", {'run_history': 'Was asked who at court would have listened, and could not think of anyone', 'reputation.honor': 1}),
])

scene('own_royal_choice', """
You take the back room at the inn, and tip them out on the floor. They come up to your knees.
There are two thousand one hundred and six. None of them has been opened. The seals are all different: a thumb, a button, the end of a spoon. There is flour in the creases.
You pick one up.
_To the King. Sir we have a well but it is gone bad. It would want eleven silver for a new one. We are nineteen houses. We would pay it back. Please could you say soon as it is summer._
It is from seven years ago.
You were in the palace. You were probably at lunch.
@Hanne: Is it a good one?
She is standing in the door. She has not taken her coat off. She has carried them for nine years, and she wants to know if it was worth it, and she is afraid to come in.
""", [
    ('Read every one. Do not sleep until it is done', 'own_royal_one', """
You begin at one end. You read them all aloud, because she cannot. A well. A son. A bridge. Somebody would like it to be known that his neighbour is a good man. Somebody wants to know if the King likes honey, and if so what sort.
On the second night you lose your voice, and you go on in a whisper. On the third you are not altogether sure which year it is. You do not skip any. At noon there is only the floor.
You write three words at the bottom of each. _I read this._
""", {'health': -5, 'run_history': 'Read two thousand one hundred and six petitions in three nights'},
     check('constitution', 10, 'own_royal_two', """
You begin at one end. You read them all aloud, because she cannot. A well. A son. A bridge.
Some time on the second night, the words begin to swim. You put your head down for a moment. When you lift it, it is broad day, and there is a coat over you. There are voices.
The door is open. The room is full of people. There is a carter sitting on the floor, with his finger under a line of writing, reading it to a woman you have never seen.
""")),
    ('Open the door, and ask who in the inn can read', 'own_royal_two', """
There is a silence in the taproom. A carter puts his hand up, as if he were at school. Then a pedlar. Then a girl of about eleven.
@Carter: What is it? Is it work?
You think about how to put it. It is letters, you say. They were sent to my family. We did not open them. I cannot do it by myself.
You have never said that sentence before in your life. It was not as bad as you had been told.
""", {'reputation.commonfolk': 2}),
    ('Find the ones where there is still time, and ride', 'own_royal_one', """
You sort them on your knees, by how long a person can wait. Most of them could not. You make yourself put those on their own pile. It is the tall one.
But there is a bridge still down. There is a man still in the debtors' house at Marl. There is a village with a bad well, nineteen houses, and it might, it just might, have been too stubborn to leave.
You are in the saddle by dawn. There are forty-one letters inside your coat.
""", {'run_history': 'Found forty-one petitions, out of two thousand, that were not yet too late'}),
])

scene('own_royal_one', """
The well is the last one. You had been putting it off.
There are six houses, not nineteen. An old woman comes out with a stick. You get down off the horse. You have the letter in your hand, and you find that you cannot remember how you had meant to begin.
You give it to her. She holds it a long way off, to see.
@Old Woman: That's my Edwin's writing.
She reads it all the way to the end. She reads what you have put at the bottom.
@Old Woman: He used to go up the hill, and look out for the answer. Every evening. I told him, they're busy.
It is late, you say. I know that it is much too late.
@Old Woman: Yes. It is.
She folds it up small. She puts it in at her neck, against her skin.
@Old Woman: It came, though. I'll go and tell him. He'll be unbearable.
""", [
    ('Ask her where they wanted the well', ROAD, """
She shows you with the stick. It is a good place. He had marked it with a stone.
You are not a great deal of use with a spade. The other five houses come out, to watch the royal blisters. By the evening they are digging as well, mostly out of pity.
At eleven feet it comes up sweet.
""", end('answered', 'constitution', 'Answered a petition seven years late, and dug the well', reputation__commonfolk=2)),
    ('Go up the hill with her, and tell him yourself', ROAD, """
It is only a wooden marker, with a view. You stand up straight. You tell him who you are, and what your family did. You tell him that it was a good letter, and quite short, and that he spelled everything right.
The old woman pats the wood.
@Old Woman: There. I _said._
Somebody will come on Monday about the well. You have written it down.
""", end('answered', 'charisma', 'Read a dead man the answer to his letter, on the hill where he used to wait for it', reputation__honor=2)),
])

scene('own_royal_two', """
It goes on for four days. The innkeeper has given up trying to sell anybody anything.
They sit on the stairs. They sit along the bar. When somebody gets to the end of one they say the name of the village, out loud, and if anybody comes from near there they take it. It is as simple as that. You had grown up being told that it was very difficult.
@Carter: Nether Marl. A bridge. That's on my way. I've got planks.
@Pedlar: Debtors' house. My brother's on the door there.
Hanne goes round with the kettle. The girl of eleven has been teaching her. She can do _please_ now. It turned out to be the best one to begin with, as it is in all of them.
On the last night an old drover reads one half through, and stops. He starts again. His lips are moving. Then he puts it down on his knee, and smooths it out, and smooths it out.
@Drover: This is my mum's.
Nobody says anything. After a bit, somebody moves up on the bench, so that they are leaning on him.
@Drover: She never said that she'd written.
""", [
    ('Ask him to read it to everybody', ROAD, """
He does. It is about a pig. It is really very funny. She wanted the King to come and look at it.
You laugh until your ribs hurt, all of you. He is laughing the hardest, with the tears running into his beard.
You think about your father, with this in his hand. You think that he would have liked it. You think that nobody ever told him that he was allowed to.
""", end('shared', 'charisma', "Let a whole inn read the King's unopened letters, and answer them", reputation__commonfolk=2)),
    ('Give Hanne a pen', ROAD, """
It takes her most of an evening. She does it with her tongue out.
She gives it to you, folded, with a thumb for a seal. You open it there and then, in front of everybody, so that there can be no mistake about it.
_Please may I be a clerk._
You read it twice. You say yes. You say it out loud, on the same day that it was sent. As far as anyone knows, it has never been done before.
""", end('shared', 'intelligence', "Opened a scullery maid's petition on the day it was written, and said yes", reputation__honor=1)),
])

# -------------------------------------------------------------- wanderer

scene('own_wanderer', """
It is only a ferry house. You had stopped for the rain.
There is a row of nails inside the door, for coats. You put yours up. There is a very old one on the next nail, green once, with the elbows gone. It has four buttons down the front, and then a bit of thread.
You stand there. The water runs off your hat.
You do not have to take it out. You know. But you take it out anyway, and you hold it up beside the others. It is a good deal smoother than they are.
@A Man's Voice: Shut that door, you're letting the river in!
He comes round the corner with a ladle in his hand. He has got fat. He has a little girl standing on his foot, with her arms round his leg, going for a ride.
You had not been able to remember his face. It was this one.
""", [
    ('"Osric"', 'own_wanderer_choice', """
He looks at you. He goes on looking. The ladle drips.
Then all of it goes out of his face at once, and what is left is somebody you used to know, standing in a very warm kitchen.
He puts the ladle down on nothing, and it falls on the floor.
@Osric: Oh, no. Oh, you grew _up._
""", {'reputation.commonfolk': 1, 'run_history': 'Found Osric, who had taught them the road, and who had stopped walking it'}),
    ('Shut the door. Put the button away, and say that you are only wet', 'own_wanderer_choice', """
He gives you soup. He tells you about the eels. He is halfway through a story about getting lost in a bog for three days when he slows down, and stops.
@Osric: There was somebody with me.
He is looking at your hands. You have picked up the spoon the way that he taught you to, so that nobody can get it off you.
""", {'health': 10, 'run_history': 'Sat at the table of the man who had taught them the road, and waited to be known'}),
])

scene('own_wanderer_choice', """
When the children have gone up, the two of you sit out on the landing stage. The rain has stopped. There is a rope across the river, as thick as your arm, and it hums.
@Osric: I should have woken you.
You do not say anything. You had been about thirteen. You woke up, and the fire was out, and there was a button on the grass.
@Osric: I told you all that stuff. The road doesn't ask. Keep walking. I made it up. I made it up as I went, because you kept _looking_ at me. The truth is, I was lonely, and my feet hurt. And I came down that hill, and there was a light on.
@Osric: I thought, if I wake them, I'll have to say it. So I didn't.
He has his big hands hanging down between his knees.
@Osric: There's a bed. It's over the boat shed. I built it the first year. I told Joan that it was for sails.
The rope hums. He does not look round.
@Osric: You don't have to say anything. But there is one.
""", [
    ('Tell him about the morning. All of it', 'own_wanderer_one', """
You tell him that you waited two days. That you thought he had gone for water. That you kept the fire in, so that he would see it. That you decided it was something you had said, and that you went through it all, everything that you had said, and you had been going through it ever since.
He does not say that he is sorry. He has started to, and stopped. He holds on to the edge of the planks, and he listens to every word, right to the end. That is better.
""", {'reputation.honor': 1}),
    ('Get up, and take hold of the ferry rope. "Show me how it works"', 'own_wanderer_one', """
The river is right up. It takes two. You lean back, and he leans back, and the whole black weight of it comes along by inches. You cannot talk. You can only breathe, both of you, at the same time.
Somewhere around the middle you find that you are shouting at him. You do not know how long you have been doing it. It is a good place for it. He shouts back that he _knows,_ that he _knows,_ he knows. You both go on pulling.
When you get to the other side there is nobody there. There was never anybody there. You sit down on the bank, and laugh until you are sick.
""", {'run_history': 'Hauled a ferry over a river in flood, shouting the whole way'},
     check('strength', 11, 'own_wanderer_two', """
The river is right up. It takes two, and you are tired, and you did not know how tired. The rope goes through your hands and takes the skin with it. Osric gets a turn round the post, just in time.
He looks at your palms in the light from the door. He goes and gets the salve. He does it all without a word, very carefully, the way he did when you were nine.
It was not what you had wanted to say to him. You find that you cannot say it now. It is hard to shout at somebody who is blowing on your hand.
""")),
    ('"It was a long time ago." Say good night', 'own_wanderer_two', """
@Osric: Is that all?
You think about it. You do want to be kind. And it is late, and he has a family asleep up there.
That is all, you say.
He nods. He looks relieved, and he looks as if you had hit him. You have been polite to a great many people, up and down this road. You had never seen before what it does.
""", {}),
])

scene('own_wanderer_one', """
There is a little window over the boat shed, and a real mattress. Somebody has been airing it. Somebody has been airing it for a good many years.
You sleep until noon. You had not known that you could.
When you come down, the green coat is on the kitchen table, and Osric is sitting in front of it with his glasses on. He has a needle, and he cannot get the thread to go in.
@Little Girl: He says that you've got our button.
You put it down on the table. It looks very small there. You had it for so long. You used to touch it for luck, on bad nights, and you never knew if you were being loyal, or only a coward.
You think now that it was not either. You were keeping his place for him.
@Osric: Well, go on, then. You always had better eyes.
""", [
    ('Sew it back on', ROAD, """
It does not match any more. It is as smooth as a pebble, and the others are all sharp. Anybody would notice.
He puts the coat on. He does it up, right to the neck. He goes about in it all day, with the stove lit, getting redder and redder.
When you go, he walks with you as far as the bend. He wakes the whole house up to do it.
""", end('sewn', 'constitution', "Sewed Osric's button back on to Osric's coat", reputation__commonfolk=1)),
    ('Cut another one off, and give it to him. Keep yours', ROAD, """
He looks at it lying in his palm. Then he looks at you.
@Osric: What's this one for?
So that you will know that I am coming back, you say.
It takes him a moment. He shuts his hand on it. The little girl wants to know why Papa is making that face. She is given one too, in the end. There is hardly anything left to hold that coat together.
""", end('sewn', 'charisma', "Gave Osric one of his own buttons, as a promise to come back", reputation__honor=1)),
])

scene('own_wanderer_two', """
You wake while it is still dark. You always do.
It is a good bed. You lie in it for a little. You can hear the whole house breathing underneath you. Then you put your boots on, very quietly, and you go down the ladder with your pack in your arms, so that it will not creak.
There is a fog on the river. The kitchen fire is out.
You have your hand on the latch before you see what you are doing.
You stand there, with the button in your pocket and your boots in your hand. You had never known what it was like from this side. It is so easy. It does not feel like leaving anybody. It feels like not wanting to be a trouble.
Over your head a board creaks. Somebody else is lying there awake up there, and listening, and he is not going to say anything. He thinks that he has not got the right.
""", [
    ('Go back up, and wake him', ROAD, """
You knock. It opens so quickly that he must have been right behind it.
_I am going now,_ you say. _I did not want you to wake up, and find it._
He gets hold of you. He smells of eels and wool. It goes on for some time.
@Osric: That's how you do it, then. God. It's only _that._
He stands at the door in his nightshirt with the lamp held up, and he is still there, waving it, when you cannot see the house.
""", end('kept', 'charisma', 'Woke Osric up to say goodbye, as he had not', reputation__honor=1)),
    ('Light the kitchen fire. Put the kettle on, and wait', ROAD, """
It catches at the third try. You make rather a lot of noise with the kettle.
He comes down, and then his wife, and then all of them, with their hair on end. Nobody asks why you have got your boots on. There is an egg each.
Then you go. It is a different thing altogether, going off in the daylight, with an egg in you, and somebody small shouting to know what you will bring her.
""", end('kept', 'wisdom', 'Stayed for breakfast at the ferry house, and left by the front door', reputation__commonfolk=1)),
])

OUT.write_text(json.dumps(scenes, indent=2, ensure_ascii=False) + '\n')
print(len(scenes), 'scenes,', sum(len(s['narrative'].split()) + sum(
    len((c['aftermath'] + ' ' + c.get('aftermathFailure', '')).split()) for c in s['choices']) for s in scenes), 'words')
