#!/usr/bin/env python3
"""Writes assets/scenes/somebody_from_home.json.

Every life opens with a choice made at home. Long after, at a crossroads,
somebody from that first page walks up and says what became of it: one
visit for each origin, told differently by what the hero did.

Plain on purpose: short words, short sentences, one thought at a time.
Run: python3 tool/story/home.py
"""
import json
import pathlib

OUT = pathlib.Path(__file__).parents[2] / 'assets/scenes/somebody_from_home.json'
scenes = []


def tidy(text):
    """One line per paragraph; a blank line between them."""
    return '\n\n'.join(p.strip() for p in text.strip().split('\n') if p.strip())


def scene(id, text, choices, variants=None):
    s = {'sceneId': id, 'arcId': 'somebody_from_home', 'illustrationId': None,
         'narrative': tidy(text)}
    if variants:
        s['narrativeVariants'] = {k: tidy(v) for k, v in variants}
    s['choices'] = []
    for n, (label, to, after, effects) in enumerate(choices):
        s['choices'].append({
            'id': f'{id}_{n + 1}', 'label': label, 'aftermath': tidy(after),
            'outcomeSuccessNode': to, 'effects': effects})
    scenes.append(s)


ROAD = 'road_crossroads'

# --------------------------------------------------------------- civilian

nessa = """
There is a girl asleep against the well with her boots on the wrong feet. You know those boots. They used to be yours.
@Nessa: I walked. Mam knows. Well, she knows by now.
She is thinner. She is also taller, which nobody asked for.
"""
fields = {
    'went_home': """
@Nessa: The east field came up. The bit you dug. It came up in a straight line, so you can see where you were.
""",
    'sent_word': """
@Nessa: Your money bought beans. We ate beans until I dreamed about them. Nobody died, though. Not one.
""",
    'continued_on': """
@Nessa: I was angry with you. You heard we were in trouble, and you kept walking. I practised what I would say the whole way here.
She looks at her boots.
@Nessa: I can't remember any of it now.
""",
}
bread = """
She takes something out of her coat. It is the heel of a loaf, wrapped in the good cloth.
@Nessa: You left us half your supper. So this is half of mine. Mam says that makes us level.
"""
promise = """
@Nessa: You said you'd bring food back before the pantry was bare. It was bare in spring. I'm not cross. Mam said somebody should tell you, so you'd stop worrying about being late.
She takes the heel of a loaf out of her coat, wrapped in the good cloth.
@Nessa: So I brought you some instead.
"""
scene('home_civilian', nessa + promise, [
    ('Break the bread and give her the bigger piece', 'home_civilian_after',
     """
You break it, and give her the bigger piece. She looks at it. She gives it back, and takes the small one.
@Nessa: Don't. I've been practising being the one who brings things.
""", {'reputation.honor': 1, 'health': 8, 'run_history': 'Shared a heel of bread from home with Nessa, who had walked for days to bring it'}),
    ('Say you are sorry that you were not there', 'home_civilian_after',
     """
You say it. You had thought it would be harder. It is only four words.
@Nessa: I know. I just wanted to hear it. I'm not going to do anything with it.
Then she leans on you, all at once, like a fence going over.
""", {'reputation.commonfolk': 1, 'health': 8, 'run_history': 'Told Nessa the truth about not being home, and was forgiven'}),
], [
    (f"flags.civilian_aldenmoor_choice == '{k}' && flags.civilian_shared_meal == {m}",
     nessa + fields[k] + (bread if m == 'true' else promise))
    for k in fields for m in ('true', 'false')
])
scene('home_civilian_after', """
You put her on a carter's wagon in the morning. He is going her way and he has daughters.
@Nessa: Joren the miller says to tell you. That list you made, of the doors with red ribbons? He took it to the grain office. He read every name out loud. It took all day. They took the ribbons down to make him stop.
The wagon moves off. She waves until the bend. Then you see one arm come out past the bend, still waving.
You had thought you left home with nothing. You left with a list of names, and somebody read it.
""", [
    ('Put the good cloth in your pack, folded', ROAD,
     """
You will have to take it back to her one day. That is what it is for. You did not see it until now.
""", {'reputation.commonfolk': 1, 'attributes.charisma': 1, 'run_history': 'Learned that the names written down at the village gate had been read aloud, and the debts dropped'}),
])

# -------------------------------------------------------------------- elf

scene('home_elf', """
Somebody is singing at the well, badly.
You stop. You know the song. It is eight hundred years old, and it is a warning. You taught it to one child, once, with your knees in the mud.
Now there are nine children singing it, and a skipping rope.
_Bitter the river and bitter the grain, boil it and boil it and boil it again._
That last line is not yours. Somebody has added to it.
@Child: You've got to boil it three times. Everyone knows that. It's in the song.
You ask who made up the song. The girl with the rope thinks you are a bit slow.
@Child: Nobody made it up. It's just always been.
""", [
    ('Learn the new line from her', 'home_elf_after',
     """
She makes you sing it four times, until you get it right. The others join in. A carter puts his head out of his wagon to see who is making that noise.
You have not been taught anything by anyone for a hundred and ten years. You had forgotten that it feels like this.
""", {'reputation.commonfolk': 2, 'run_history': 'Learned a new verse of an old elven warning from a child with a skipping rope'}),
    ('Ask how many in her village fell ill', 'home_elf_after',
     """
@Child: Ours? None. The village up the river had lots. They don't have the song.
She skips twice.
@Child: They do now. My cousin took it to them.
""", {'reputation.honor': 1, 'run_history': 'Learned that a warning-song had kept a whole village from the blight'}),
])
scene('home_elf_after', """
There is a pear on your pack when you come back to it. It is a winter pear, cut in half with a small bone knife. The other half is gone.
You look at the trees for a long time. Nothing moves. She would be disappointed in herself if it did.
Sael always said that the young kingdoms forget everything. She said that telling them was like writing on water.
She has come nine days on foot to hear nine children sing. She has not said that you were right. She has left you half a pear, and among your people that is a long speech.
""", [
    ('Eat your half, and leave the core where she will find it', ROAD,
     """
It is very sweet. The seeds you keep.
When you look back from the bend, the core has gone from the wall.
""", {'health': 10, 'attributes.wisdom': 1, 'run_history': 'Shared a winter pear with an aunt who would not be seen'}),
])

# ------------------------------------------------------------------ dwarf

scene('home_dwarf', """
A dwarf is sitting on the inn step with his arm in a sling. He is about nineteen, which is no age at all. He gets up too fast when he sees you.
@Odrin: You're the smith. You put your mark on the stair rail. Third gallery, by the bad crack.
You did. You had packed for the lowlands already. You scratched your mark there, so that somebody would have to go down and look.
@Odrin: That was me. I was the somebody. I drew the short straw.
He holds the good hand out flat, and shows you how the roof came in.
@Odrin: It went that same night. There should have been forty on that stair, for the late shift. There was only me, because I had sent them all home. Because of your mark.
""", [
    ('Ask him about the arm', 'home_dwarf_after',
     """
@Odrin: This? It's nothing. It's the best thing I own. My mother has told the whole mountain about this arm.
Then his mouth goes wrong, and he sits down again.
@Odrin: I still hear it, though. When it's quiet. Does that stop?
You tell him the truth. It gets further away. It does not stop. He nods, as if you had handed him a tool he could use.
""", {'reputation.honor': 1, 'run_history': 'Met the young dwarf who had gone to check a marked crack, and saved forty miners'}),
    ('Tell him that you nearly did not stop to make the mark', 'home_dwarf_after',
     """
You tell him. You were late. The courier was shouting. It took as long as tying a boot.
@Odrin: Forty people.
@You: Yes.
@Odrin: As long as tying a boot.
Neither of you says anything for a while.
""", {'reputation.honor': 2, 'run_history': 'Told a young miner how close the warning came to never being left'}),
])
scene('home_dwarf_after', """
He has brought you something. He carried it eleven days with one arm. It is a piece of the stair rail, as long as your hand, with your mark on it.
@Odrin: They cut it out before they shored the place up. The late shift wanted you to have it. They all signed the back.
You turn it over. There are forty names. Some are very small, because they had to fit the last ones in.
Your master used to say that good work is work nobody notices. The roof stays up, and people walk under it, and they never know.
He was right, and he was wrong. You run your thumb over the names.
""", [
    ('Fix it to the inside of your shield arm', ROAD,
     """
You rivet it on that evening, at the smith's under the hedge. It adds almost no weight.
It stops being cold after a minute or two. Iron does that, if you keep it close.
""", {'health': 10, 'attributes.constitution': 1, 'run_history': 'Was given a piece of iron signed by forty miners who had lived'}),
])

# ---------------------------------------------------------------- vampire

scene('home_vampire', """
You smell the soup before you see who has it. Barley and leek. Somebody has carried it a long way with a cloth tied over the pot.
It is the innkeeper, Sella. Beside her stands a boy with a brass button on a string round his neck. His heart is steady now. The last time you heard it, it was the loudest thing in the world.
@Tomas: That's them. That's who gave me the water.
Sella walks straight up to you. Nobody does that. She looks at your face, and at your hands, and at the way that you are standing down the wind from them both.
@Sella: You were hungry. That day at the well. He says you kept stepping back from him. He thought you were afraid of the sickness.
She has worked it out. You can hear that she has. She has worked it out, and come anyway, and brought her brother.
""", [
    ('Tell her the truth. You were hungry, and it was close', 'home_vampire_after',
     """
You tell her. You do not make it prettier than it was.
She takes a while. The boy looks from one of you to the other.
@Sella: Well. I run an inn. I know a bit about hungry people. Most of them take it out on somebody.
She puts the pot into your hands.
@Sella: You sent him home to me.
""", {'reputation.honor': 2, 'run_history': 'Told an innkeeper how near her brother had come to harm, and was thanked'}),
    ('Ask the boy how his father is', 'home_vampire_after',
     """
@Tomas: He died.
He says it like somebody putting down a bucket.
@Tomas: But I was there. If I'd kept running I wouldn't have been. I held his hand. He knew it was me.
Sella puts her palm on the top of his head and leaves it there.
""", {'reputation.commonfolk': 1, 'run_history': 'Learned that a boy sent home in time had been able to say goodbye to his father'}),
])
scene('home_vampire_after', """
You cannot eat the soup. All three of you know it. You sit with the bowl in your lap, because it is warm, and because it was made for you.
Nobody has cooked for you in two hundred years. There was never any point.
When they go, the boy runs back. He has pulled the button off its string.
@Tomas: You should have it. It's for looking for people. I've been found.
You have another button like it, in a small box, that you have never explained to anyone. It belonged to somebody you did not find in time.
You put the two of them together. They do not match. They sound nice, though, one against the other.
""", [
    ('Carry both', ROAD,
     """
All that week they click together when you walk. You had always moved without a sound. You find that you do not mind.
""", {'health': 10, 'attributes.charisma': 1, 'run_history': 'Was brought soup by people who knew what they were feeding'}),
])

# -------------------------------------------------------------- mercenary

scene('home_mercenary', """
A baker is unloading at the inn. You know her shoulders before you know her face. There is still flour on both sleeves.
Behind her walks a young man with a crossbow on his back. He is twenty now, perhaps. He stops when he sees you, and then he does something odd. He takes the crossbow off, and puts it down on the grass.
@Guard: You did this. In the alley. I had a bolt on you, and you put your sword down first.
@Baker: The Grey Vetch came back. Twenty of them, a week after you left. They wanted a frightened town. Frightened towns shoot at each other.
@Guard: But you'd drawn us the lanes. And everybody knew where to stand. So nobody ran. We just stood there and looked at them.
He laughs, as if he still does not believe it.
@Guard: They left. They had to go and find somebody who was scared.
""", [
    ('Ask who was leading them', 'home_mercenary_after',
     """
@Guard: An old man. Grey beard. He saw your map nailed up in the granary. He read it for a long time.
@Guard: He said, _I taught that one._ He didn't say it angry. Then he took them all away.
You had not known that he could still do that to you, from so far off.
""", {'reputation.honor': 1, 'run_history': 'Learned that an old captain had read their map on a granary wall, and turned his company round'}),
    ('Tell the young man that he did well', 'home_mercenary_after',
     """
You say it plainly, the way the old captain never did. You did well. You held.
He goes red to the ears. He picks the crossbow up, and puts it down again.
@Baker: He'll be no use for a week now. Thank you very much.
But she is smiling into her sleeve.
""", {'reputation.commonfolk': 2, 'run_history': 'Told a young guard what no captain had ever told them: well done'}),
])
scene('home_mercenary_after', """
The baker will not take money for the loaf. She did not last time, either. You had called it pay, that day. It was easier to carry if it was pay.
@Baker: The iron pot at the granary. We bang it three times for breakfast now. The boy said you'd told him about it. He said you'd like to know there was one.
That night you wake before dawn, as you always do, waiting for the ladle.
It is quiet. Then, a long way off across the fields, somebody hits a pot. Once. Twice. Three times.
It cannot be theirs. It is miles too far. Some other kitchen has the same habit, that is all.
You get up anyway. For the first time in years, it is only breakfast.
""", [
    ('Leave the old company badge on the milestone', ROAD,
     """
You set it down where the sun will get to it. A badge says who you answer to.
You take the bread.
""", {'health': 10, 'attributes.dexterity': 1, 'run_history': 'Left the badge of the Grey Vetch Company on a milestone, and did not go back for it'}),
])

# -------------------------------------------------------------------- orc

cart = """
The wagon at the well has an open hand painted on the side. The old woman on the box is asleep, or pretending. She opens one eye.
"""
scene('home_orc', cart + """
@Brakka: It's the one with the honest face. The one who said their name to a captain, as if he could hold it.
She gets down. She does it slowly, and she hits your hand away when you try to help.
@Brakka: I go through that ford every month now. The same captain. Every month he says, _Whose word?_ And I say yours. And he lifts the bar.
She holds up a salt-cake with the stamp on it.
@Brakka: Last month I forgot to say it. He said it for me.
""", [
    ('Ask her what the camp says of you now', 'home_orc_after',
     """
@Brakka: They argue. Your aunt says you have gone soft. She says it at every fire. She says it so often that I think she is boasting.
She squints at you.
@Brakka: You swore to come back with the truth. They have not forgotten. But nobody has asked how long it will take. You understand? That is the polite part.
""", {'reputation.honor': 1, 'run_history': 'Heard that the Ashbound still argue about them, which is an honour'}),
    ('Unload the wagon with her', 'home_orc_after',
     """
There are two hundred cakes. You carry them, and she counts. Halfway through, a lowland carter gets down and starts to carry too. He does not say why.
Then his son. Then two drovers.
Brakka counts louder, so that nobody will see her face.
""", {'reputation.commonfolk': 2, 'run_history': 'Unloaded Ashbound salt-cakes with lowlanders who joined in without being asked'}),
], [
    ('flags.orc_border_compromise == true', cart + """
@Brakka: It's the one who threw half my cakes to the dogs.
You had paid three guards with food, to get the rest past them. She had cursed you for it, and then held on to your arm. You have thought about both.
She gets down. She does it slowly, and she hits your hand away when you try to help.
@Brakka: I was a week angry. Then I got to the fields. There were ninety people there, and I had a hundred cakes. If I had stood at that ford and been proud, I'd have had two hundred cakes, and come a day too late.
She holds up a salt-cake with the stamp on it.
@Brakka: I still say it was ugly. I have come to say thank you for doing the ugly thing, so I did not have to.
"""),
])
scene('home_orc_after', """
She has a message. She stands up straight to give it, because it is not hers.
@Brakka: From Kesh. She says: _They are calling the lowlander on our side a raider, and the one on theirs a coward. Good. Then you are standing in the right place._
She thinks.
@Brakka: And then she said to ask if you were eating. But I was not to tell you that she asked.
You look at the token your aunt gave you. An open hand on one side, a closed fist on the other. You used to think it meant that you must choose.
You turn it over, and over again. It is one piece of wood.
""", [
    ('Send a salt-cake back to Kesh with a bite out of it', ROAD,
     """
Brakka looks at the bite mark, and begins to laugh. She laughs until she has to hold the wheel.
@Brakka: She'll say you've no manners. She'll keep it for a year.
""", {'health': 10, 'attributes.strength': 1, 'run_history': 'Answered a worried aunt with a bitten salt-cake'}),
])

# ------------------------------------------------------------------ demon

student = """
Somebody has chalked a circle on the flat stone by the well.
Your hand is on the pendant before you have thought. Then you look again. It is a sundial. It is quite a good one.
@Pim: It's only for telling the time. I promise. I don't do the other sort.
It is the apprentice. Not crying, this time. It takes you a moment to know the face without that.
"""
scene('home_demon', student + """
@Pim: The warden asked me about you, after. For weeks. I said I didn't know your name. You had told it to him, straight out, to keep him off me. So he knew that I was lying. And he let me.
""", [
    ('Ask about the mother', 'home_demon_after',
     """
@Pim: She died in the autumn.
He rubs a line out with his thumb, and draws it straighter.
@Pim: I was angry at you. I thought, they could have told me. They could have opened the door just a bit. But then I'd have been in the cellar with a book. All that time. I'd have missed it.
@Pim: She taught me how to make bread. We had four months of bread.
""", {'reputation.honor': 1, 'run_history': 'Learned that an apprentice, turned from a summoning, had spent four months baking with his mother'}),
    ('Say that the circle is well drawn', 'home_demon_after',
     """
@Pim: The first one was terrible. I've looked it up since. It would have let in something the size of a church.
He goes pale, just thinking of it. Then he laughs. Then he sees your face, and stops.
@Pim: You knew. You just rubbed it out with your foot. Like it was nothing. So that I wouldn't be scared.
""", {'reputation.commonfolk': 1, 'run_history': 'Met again the apprentice whose circle they had once rubbed out'}),
], [
    ('flags.demon_evaded_warden == true', student + """
@Pim: I saw you, you know. From behind the fountain. You ran so that he'd run after you. Nobody's ever got into trouble on purpose for me before.
"""),
])
scene('home_demon_after', """
He walks with you as far as the last fence. He has something to ask, and he goes all round it first.
@Pim: Back then I asked if you were one of them. And you said, _I am the person who stopped you. Start there._
@Pim: I did start there. I wrote it over my bed. When somebody tells me what I am, I think of what I've done that day, and I start there.
You were given three names. A command, and an insult, and one that you chose alone, into a rain barrel, with nobody to hear it.
@Pim: So what is it? Your name. You told the warden, or somebody did. I never heard it.
""", [
    ('Tell him your name', ROAD,
     """
You tell him. He says it back, carefully, to be sure that he has it right.
It is a small thing. But somebody who loves the sound of bread rising has said your name, in the open air, in daylight, with no chalk anywhere. The pendant stays cold.
""", {'health': 10, 'attributes.wisdom': 1, 'run_history': 'Gave a chosen name to somebody who only wanted to know it'}),
])

# ------------------------------------------------------------------ royal

inn = """
A woman in a travelling cloak is losing at cards to three carters. She is losing on purpose. You know, because she is the one who taught you how.
@Bess: Your Highness. Don't get up. You never did, for me.
Bess, from the palace kitchen. She was twelve when you were seven. Your mother wrote her name in the notebook.
"""
scene('home_royal', inn + """
@Bess: I was with the Queen, near the end. Did they ever tell you that? They wouldn't have. I was only there for the grate.
@Bess: She had me open the window. In January. She said, _The child likes a window open._ You weren't there. You were four rooms off. But she wanted the same air.
""", [
    ('Show her the notebook', 'home_royal_after',
     """
She does not touch it at first. She wipes her hands, though they are clean.
Then she finds the page. _Bess, who cheats, and has a kind heart, and must never be made to stop doing either._
She reads it three times. She has to give it back quickly, because of the ink.
""", {'reputation.commonfolk': 2, 'run_history': "Showed a kitchen maid what the Queen had written of her"}),
    ('Ask her to deal you in', 'home_royal_after',
     """
She deals. She cheats. You cheat back. By the third hand the carters have put down their cards, and are only watching.
Nobody has beaten you at anything since you were fourteen. You had thought it was because you were good.
""", {'reputation.honor': 1, 'run_history': 'Lost at cards to an old friend from the palace kitchen'}),
], [
    ('flags.royal_tavern_mercy == true', """
A man is waiting by the well with his hat in both hands. It takes you a moment. The last time you saw those hands, there was a knife in one of them.
@Stranger: I'm not here to start anything.
You had put down your sword that day, and asked him his brother's name. Jory. He had said it into the sawdust.
@Stranger: Nobody had asked me. Not in two years. They'd say sorry for your loss. They'd never say, who was he? And I went home, and I couldn't stop talking. I told my wife everything. How he sang. How bad he was at it.
@Stranger: I was going to be a man who stabbed somebody. I was that close. I wanted you to know I'm not one.
"""),
    ('flags.royal_tavern_threat == true', """
A man is watering a horse at the well. He sees you, and his whole body goes still. The bucket runs over on to his boots.
You had held a sword to his throat in a tavern, once. You told him to remember your face. He has.
There is a boy with him, eight or nine. The boy looks up at his father, and then at you. He is learning what to be afraid of.
@Stranger: We're just going. We don't want any trouble, Highness. We're just going.
He came at you with a knife, that night. His brother had died on a tax road, for your family's silver. You never asked what the brother was called.
"""),
])
# What is said next depends on who came, so the threat has its own page.
scenes[-1]['choices'][0]['condition'] = scenes[-1]['choices'][1]['condition'] = (
    'flags.royal_tavern_mercy == false && flags.royal_tavern_threat == false')
scenes[-1]['choices'] += [
    {'id': 'home_royal_3', 'label': 'Ask him to tell you how Jory sang',
     'condition': 'flags.royal_tavern_mercy == true',
     'aftermath': tidy("""
He tells you. He does the voice. It is truly dreadful, and an old carter at the fire starts to laugh, and then the man is laughing too, with his eyes running.
For as long as it lasts there are three people at the well.
"""), 'outcomeSuccessNode': 'home_royal_after',
     'effects': {'reputation.commonfolk': 2, 'run_history': 'Heard how Jory, dead on a tax road, used to sing'}},
    {'id': 'home_royal_4', 'label': 'Kneel down in the wet, and ask him his brother\'s name',
     'condition': 'flags.royal_tavern_threat == true',
     'aftermath': tidy("""
It is a long time before he says it.
@Stranger: Jory.
You say it back. You say that you should have asked the first time. The mud is coming through at the knees, and you stay where you are.
The boy is watching very hard. You see him change his mind about something.
"""), 'outcomeSuccessNode': 'home_royal_after',
     'effects': {'reputation.honor': 2, 'reputation.infamy': -1, 'run_history': "Went back for a question they had once been too proud to ask: a dead man's name"}},
    {'id': 'home_royal_5', 'label': 'Let them go. There is nothing you can say',
     'condition': 'flags.royal_tavern_threat == true',
     'aftermath': tidy("""
You step back off the path. He takes the boy's hand, and they go past you with their heads down.
You wanted him to remember your face. He will. He will give it to his son.
"""), 'outcomeSuccessNode': 'home_royal_after',
     'effects': {'run_history': 'Saw a man they had once frightened, and saw that it had lasted'}},
]
scene('home_royal_after', """
That night you open your mother's book. You have read it so often that it falls open by itself.
_A child should know the world has air in it before they are taught it has walls._
You had always thought that it was about you. A thing she wished for you.
Now you think of all the people you have met on this road, and who shut them in. You turn to the back, where there is one clean page. You had been saving it. You did not know for what.
""", [
    ('Write down a name', ROAD,
     """
You write it small, and leave room below for the rest. There are going to be a good many.
Then you get up, and leave the shutter unlatched.
""", {'health': 10, 'attributes.charisma': 1, 'run_history': "Wrote the first new name in their mother's notebook"}),
])

# --------------------------------------------------------------- wanderer

cart = """
You hear the cart before you see it. It rattles like a kitchen falling downstairs. There is only one cart in the realm that sounds like that.
@Ferrick: There you are. I said to the mule, that's them. The mule said nothing. He's a snob.
"""
toll = [
    ("npc.the_tollkeeper.status == 'redeemed'", cart + """
He has news, and he has been saving it.
@Ferrick: Your Tollkeeper. He does my books now. Mine! He found out that I'd been cheating myself for eleven years. He was very kind about it.
@Ferrick: He keeps a jar on the desk. Ten silver goes in every month. He's got a list of everybody he ever stopped on that road. He sends it back to them, one at a time. He says that at this rate he'll be honest by the time he's seventy.
"""),
    ("npc.the_tollkeeper.status == 'surrendered'", cart + """
@Ferrick: They tried your Tollkeeper at the spring assize. I went and stood up for him. Me! He had me tied to a tree for two days.
@Ferrick: I told them, he said sorry every time he checked the knots. I said, there's a man in there, somebody ought to go in and get him. They gave him four years, not the rope.
He fusses with a strap.
@Ferrick: I send him the odd thing. Pencils. He likes a pencil.
"""),
    ("npc.the_tollkeeper.status == 'spared'", cart + """
@Ferrick: I saw your Tollkeeper. He's selling onions at the Bramble Bridge market. He saw me, too. He went the colour of milk.
@Ferrick: I bought an onion. What else could I do? He gave me the right change. We both looked at it for a bit.
"""),
    ("npc.the_tollkeeper.status == 'dead'", cart + """
@Ferrick: I went back that way. There's a sort of mound, where your Tollkeeper is. Somebody's put a stone on it.
He does not look at you.
@Ferrick: All right. It was me. He had me tied to a tree. I ought to have danced. But he used to say sorry when he checked the knots, and it's been bothering me.
"""),
]
she = {
    'disappeared': """
@Ferrick: Now, this next bit never happened. I sold a comb to a woman up north. Black hair, spectacles, a schoolteacher's voice. She paid, and then she stood just where I couldn't see round her. I only know one person who stands like that.
@Ferrick: She said, _If you meet anyone who asks no questions, tell them the class is learning to count, and nobody is watching the road._
He scratches his chin.
@Ferrick: I said I didn't know what that meant. I'm a good liar. It's my best stock.
""",
    'confronts_marrow': """
@Ferrick: And there's this. It's from your red-haired friend. She walked into a court of law, by the front door, in her own name. She put three years of papers on the table in front of Ysolde Marrow. They say that you could hear people breathing.
He hands you a note. It has been folded very small.
_I was so frightened that I counted the exits. There were four. I stayed. I thought you would like to know what it looked like from the inside. S._
""",
    'stays_on_road': """
@Saoirse: He's going to tell it wrong, so I'll do it.
She is sitting on the tail of the cart, with her boots off. You had wondered where she had got to. Her back is to the road.
You both notice it at the same time. Her back is to the road.
@Saoirse: Huh.
She thinks of turning round. You can see it. Then she goes on eating her apple.
""",
}
plain = """
@Ferrick: You get all sorts of news on a cart. Most of it's rubbish. But people ask after you. You'd be surprised. They say, that one who came through, are they still going? I say, last I heard.
"""
scene('home_wanderer', cart + """
@Ferrick: You bought nothing from me, or something, the first day we met. I forget. I never forget what people buy. So it must have been that I liked you.
""", [
    ('Sit up on the tailgate beside him', 'home_wanderer_after',
     """
There is just room, between a birdcage and half a clock. He passes you something hot in a cup with no handle.
""", {'npc.old_ferrick.trust': 1, 'health': 5, 'run_history': "Sat on Ferrick's tailgate and heard the news of the road"}),
], toll)
scene('home_wanderer_after', plain, [
    ('Ask him why he always stops for you', ROAD,
     """
@Ferrick: Because you never asked me for a price on that.
He clicks his tongue at the mule.
@Ferrick: People think that you've got to stay somewhere to belong to it. I've not slept two nights in one place since I was nine. And there's a cup on this cart with your thumb-mark in the handle that isn't there. You think about that.
""", {'npc.old_ferrick.trust': 1, 'health': 10, 'attributes.wisdom': 1, 'run_history': 'Learned from Old Ferrick that you can belong to a road'}),
], [(f"flags.saoirse_resolution == '{k}'", v + (
    '' if k == 'stays_on_road' else """
You had thought of the road as a place where people pass each other, and are gone.
""")) for k, v in she.items()])

OUT.write_text(json.dumps(scenes, indent=2, ensure_ascii=False) + '\n')
print(len(scenes), 'scenes,', sum(
    len(t.split()) for s in scenes
    for t in [s['narrative'], *s.get('narrativeVariants', {}).values()]), 'words')
