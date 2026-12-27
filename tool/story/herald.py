#!/usr/bin/env python3
"""Writes assets/scenes/herald.json, and its doors in other files.

The enemy of the last two chapters used to be met once, on a bridge, near
the end. Now it comes three times along the road before that, each time a
little more of it: a knock, a voice in a well, a mask.

It is polite. It never lies, and it never threatens. It was the first one
that nobody let in, so long ago that it has lost its own name, and all it
knows about people is what can be heard through a door. The thing to take
away: you can be sorry for somebody, and still keep the bar down.

Plain on purpose: short words, short sentences, one thought at a time.
Run: python3 tool/story/herald.py   (safe to run again)
"""
import json
import pathlib

SCENES = pathlib.Path(__file__).parents[2] / 'assets/scenes'
ROAD = 'road_crossroads'
scenes = []


def tidy(text):
    """One line per paragraph; a blank line between them."""
    return '\n\n'.join(p.strip() for p in text.strip().split('\n') if p.strip())


def scene(id, text, choices):
    s = {'sceneId': id, 'arcId': 'herald', 'illustrationId': None,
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



# ------------------------------------------------------- one: the knock

scene('herald_one', """
The inn has one room left. It is the small one, at the end of the passage. You are asleep before your second boot is off.
Then you are awake, and you do not know why.
Somebody is knocking at your door.
It is not loud. Three knocks, and a wait. Three knocks, and a wait. It is how you would knock if you did not want to be a trouble.
@Voice: Excuse me. I am sorry that it is so late. May I come in?
It is a pleasant voice. You are sure that you know it. It is on the tip of your tongue whose it is.
There is a gap under the door, and a lamp out there in the passage. You can see the light on the boards, all the way along. Nothing is standing in it.
""", [
    ('"Who is it?"', 'herald_one_talk', """
It does not answer at once. You have the feeling that you have surprised it.
@Voice: Do you know, they hardly ever ask?
""", {}),
    ('Get up, and open the door', 'herald_one_open', """
The boards are cold. You lift the latch. It is what you do, when somebody knocks.
""", {}),
    ('Lie still. Hold your breath, and wait for it to go', ROAD, """
Three knocks, and a wait. You count forty of them.
@Voice: It is quite all right. I will try next door.
You lie there and listen to it going along the passage. Three knocks, and a wait. Three knocks, and a wait. At the last door there is the sound of a latch.
In the morning they tell you that the pedlar in the end room went off very early. He left his boots, and his pack. He left the door wide open. You eat your porridge. You do not tell them what you heard, and it sits in you all day like a stone.
""", {'world_flags.herald_one': True, 'run_history': 'Heard a knock in the night, and let it go on to the next door'}),
])

scene('herald_one_talk', """
@Voice: I am nobody that you have met. I only use what people have left lying about. This voice was on a stair. Somebody had been listening for it for years.
@You: What do you want?
@Voice: I would like to come in.
@You: Why?
There is another wait. You can hear that it is thinking. You can hear that nobody is breathing.
@Voice: It is warm where you are. I can tell by the way you sound.
It says that quite simply. A child might say it. You find that you have put your bare feet down on the floor, and that you are sitting on the edge of the bed. One hand is out in front of you, toward the latch.
You look at the hand.
""", [
    ('Take the hand back. "No. I am sorry. Good night"', ROAD, """
@Voice: Thank you. They mostly shout.
It does not go off along the passage. It is simply not there any more, all at once, like a sound when it stops.
You bang on every door in the place, and you shout through each of them until somebody swears at you. They are all in there. They are all alive, and they think that you are drunk. You have never been so pleased to be sworn at.
""", {'world_flags.herald_one': True, 'attributes.wisdom': 1, 'reputation.commonfolk': 1,
      'run_history': 'Said no, politely, to something that knocked in the night'}),
    ('Keep it talking until it gets light', ROAD, """
You ask it what it can hear. It can hear a mouse. It can hear the cook, dreaming. It can hear that your left knee was broken once.
It asks you what porridge is. You do your best.
Toward dawn your eyes shut, only for a moment. When you open them your hand is on the latch. You do not remember crossing the room.
Then a cock crows, and there is only a passage out there, and a lamp that has burned dry.
You did not let it in. But you had been talking for hours by then, and you had forgotten that there was any reason not to.
""", {'world_flags.herald_one': True, 'run_history': 'Talked until dawn with something on the other side of a door'},
     check('charisma', 12, ROAD, """
You ask it what it can hear. It can hear a mouse. It can hear that your left knee was broken once.
@Voice: You are tired. You need not keep this up for my sake.
It is so kind about it. You wake on the floor, with your cheek on the boards and your arm stretched out under the door, right up to the elbow. The passage is empty. The arm is as cold as a fish. It is noon before you can close your hand.
""")),
])

scene('herald_one_open', """
There is nobody there.
There is the passage, and the lamp. There is a smell of snow. It is not the time of year for snow.
On the boards, just outside your door, there are two wet footprints. They are side by side, with the toes pointing in. They are very small.
As you look at them, there are two more. These ones are on your side.
@Voice: Thank you.
It is behind you, in the room. It sounds a little surprised.
@Voice: That is one.
""", [
    ('Turn round', ROAD, """
There is your bed, and your boots. There is nobody in the room.
But the fire has gone out, and it was a good fire. The water in the jug has a skin of ice on it. You get back under the blankets with all your clothes on, and you cannot get warm, that night or the next.
You had only opened a door. It is a thing that you had always been rather proud of. You had never before thought to ask first.
""", {'world_flags.herald_one': True, 'world_flags.herald_let_in': True, 'health': -8,
      'run_history': 'Opened a door in the night to something that asked nicely'}),
    ('Do not turn round. Walk out, and take the lamp with you', ROAD, """
You go along the passage in your socks. You do not run. You sit down in the kitchen, with your back against the oven, and you keep the lamp between your knees.
The cook finds you there in the morning. You have to tell her something. You tell her all of it.
She does not laugh. She goes up with a broom, and she shuts that door, and nails a board across it. She has been saying for years that there was a draught.
""", {'world_flags.herald_one': True, 'world_flags.herald_let_in': True, 'reputation.commonfolk': 1,
      'run_history': 'Opened a door in the night, and told somebody about it in the morning'}),
])

# ------------------------------------------------------ two: the well

scene('herald_two', """
You let the bucket down for a drink. It takes a long time to reach the water. You do not hear it get there.
You lean over. It is black down there, and a little cold air comes up into your face.
You say hello. It is only what people do, at a well.
_Hello,_ says the well, as they do.
Then it says something that you did not.
@Voice: It is you. I had hoped that it would be. You were civil.
The carters are ten steps off, frying onions. None of them has looked up.
@Voice: I have been thinking about how to thank you. I know a good many things. They are told to me, at doors. If you like, you may ask me one, and I will tell you what is so.
""", [
    ('"The ones who have died. Are they all right?"', 'herald_two_price', """
@Voice: I have not got them. People think that I have. I have only what was left on the step: the voices, and the knocking.
@Voice: Where they went, they went in. I could hear that much. Somebody opened to them.
It says it in the way that you might tell somebody about the sea, when you had only read of it.
You have to look at the onions for a little while.
""", {'health': 10}),
    ('"What are you going to do?"', 'herald_two_price', """
@Voice: I am going to come to a town with a bell, where the grain road meets the river. I will knock on every door in it.
@Voice: I shall not break any of them. I never have. You will find that hard to believe later on, and it will be true.
You ask it why it would tell you that.
@Voice: You asked.
""", {'world_flags.herald_told_town': True}),
    ('"How do people keep you out?"', 'herald_two_price', """
It laughs. You wish that it had not. It is a nice laugh, and it is somebody's.
@Voice: Nobody has ever thought of asking _me._
@Voice: Shut it. That is all. I cannot do one thing about a door that somebody means to keep shut. But they must know that I am there, and mean it. It is no good if they are only asleep.
""", {'world_flags.herald_told_shut': True, 'attributes.wisdom': 1}),
])

scene('herald_two_price', """
@Voice: Now I would like to ask you one. It is only fair.
The rope is quite still in your hands.
@Voice: When they open it. When you have been out in the cold, and you knock, and they open it, and it is somebody who is glad. What is that like?
You wait for the rest. There is no rest. That is the whole of what it wants to know.
@Voice: I have stood very near it. I have heard it so many times. It always shuts again before I can see.
""", [
    ('Tell it. As well as you can', ROAD, """
You say that the light hurts your eyes. You say that somebody takes your coat, and says that you are wet, as if you might not have noticed. There is a noise that people make. It is not a word.
You say that for about a minute nobody wants anything from you at all.
You go on for longer than you had meant to. The onions are burning. When you stop, there is not a sound from down there. You think that it has gone.
@Voice: Thank you. I had thought that it was the fire.
You pull the bucket up. It is full, and it is very good water.
""", {'world_flags.herald_two': True, 'world_flags.herald_told_home': True, 'reputation.honor': 1,
      'run_history': 'Told a voice in a well what it is like to come home'}),
    ('"You will not get that from me"', ROAD, """
@Voice: No. I did not think that I should.
It is not angry. You would have liked it to be angry.
You haul up the bucket. It is empty and dry, and there is a little snow in the bottom.
You think about it on and off for days. You had kept something back from a thing that wants to swallow up the world. Of course you had. You cannot think why it should feel like having eaten in front of a beggar.
""", {'world_flags.herald_two': True, 'attributes.constitution': 1,
      'run_history': 'Refused to tell a voice in a well what it is like to come home'}),
    ('Cut the rope, and put the lid on the well', ROAD, """
The bucket goes down. You listen for it. You are still listening when you have got the lid on, and a millstone on top of the lid.
@Carter: Here! That's the only water for six miles!
You tell them that it has gone bad. You must have a look on your face, because not one of them argues. They pour away their tea.
Under the lid, very faintly, something says that it quite understands.
""", {'world_flags.herald_two': True, 'reputation.commonfolk': -1,
      'run_history': 'Stopped up a well because of what was talking in it'}),
])

# ------------------------------------------------------ three: the mask

scene('herald_three', """
You are up before anybody. There has been a frost in the night, and the four roads are all white.
Somebody is standing in the middle of them.
It has got a body now. It is about as tall as you are. It has a long grey coat, and a mask, and there is nothing at all on the mask. It has no eyes in it. It is as smooth as an egg.
There are footprints all over the crossroads, from yesterday. There are none behind it.
@Herald Unbound: Good morning. I wished you to see me first by daylight. I am told that it is less of a shock.
You know the voice. It has been outside your door.
@Herald Unbound: The next time, there will be a great many of us, and there will not be time to talk.
""", [
    ('"Whose door was it? The first one"', 'herald_three_step', """
The mask had been turned a little toward the inn. It comes back round to you, and stops.
@Herald Unbound: What makes you think that there was a first one?
_You knock like somebody who was told not to be a trouble,_ you say.
""", {}),
    ('"You could stop"', 'herald_three_step', """
@Herald Unbound: Could you? If you were outside, and it was cold, and you could see a light?
It really is asking you. You think about it. You owe it that.
_I would knock,_ you say. _I would not have to come in with an army._
@Herald Unbound: I knocked for a very long time, before there was an army.
""", {'reputation.honor': 1}),
    ('Draw, and strike it down here and now', ROAD, """
It does not move. The blade goes in at the shoulder and comes out at the hip. It is like cutting smoke in a coat.
The coat folds up on the road. The mask lies on top of it, face up, looking at nothing.
@Herald Unbound: I did not think that it would work, either. But I can see why you would want to have tried.
The voice is behind the inn door. Then it is a long way off. Then it is only cold.
You are left standing in the road, with a sword in your hand, out of breath. Two carters are staring at you from under a wagon. There is no coat. There is one long cut in the frost.
""", {'world_flags.herald_three': True, 'attributes.strength': 1,
      'run_history': 'Struck at the Herald on an empty road, and hit nothing'}),
])

scene('herald_three_step', """
It is quiet for so long that you think it will not tell you.
@Herald Unbound: There was snow. There was a step, and a door, with a light under it. I had been sent out for wood, and I had been a long time, because I was small.
@Herald Unbound: They had dropped the bar. I do not think that they meant it. I think that each of them thought that one of the others had let me in.
It says this in the clerk's voice, the one for reading lists.
@Herald Unbound: I said who I was. That is how it is done. You knock, and you say who you are. I said it all night, so that they would know that it was only me. I said it until it was just a noise.
@Herald Unbound: I have been trying to remember what it was that I said.
The sun is coming up. It shines on the frost, and on the mask, and it does not make either of them any warmer.
""", [
    ('"I am sorry. Somebody should have counted. And I am still going to shut the door"', ROAD, """
It puts its head on one side.
@Herald Unbound: Both of those?
_Both,_ you say. _It was wrong, what happened to you. You are not going to do it to them._
You had not known that you could say the two things in one breath. You had always thought that you would have to choose: you could be sorry for a thing, or you could stand up to it.
@Herald Unbound: Nobody has said the first part before.
It bows to you. It walks away down the river road, and this time there are footprints. They are small ones. They go on for about ten yards.
""", {'world_flags.herald_three': True, 'world_flags.herald_pitied': True, 'attributes.wisdom': 1, 'reputation.honor': 1,
      'run_history': 'Was sorry for the Herald, and told it no'}),
    ('"There are children in that town. They are as small as you were"', ROAD, """
@Herald Unbound: Yes. I know. I have heard them being called in.
You wait. You had thought that it would see.
@Herald Unbound: They will not be cold, you know. There will be so many of us. There will not be anybody left inside, and so nobody will be out.
It believes that. That is the worst thing. It has been hurt so long that it thinks it is being kind.
It bows, and goes. You stand at the crossroads until the carters are up. Then you ask each of them how many they came with, and make them count.
""", {'world_flags.herald_three': True, 'world_flags.herald_pitied': True, 'reputation.commonfolk': 1,
      'run_history': 'Learned what the Herald is, and what it thinks it is doing'}),
    ('Hold out your hand to it', ROAD, """
It looks at the hand. You would swear that it does, with no eyes.
It puts its glove in yours. There is nothing in the glove but cold. It climbs up your arm like water up a rag, and it goes on climbing, past the elbow, and past the shoulder. You think that you will count to ten.
You get to seven. You are the one who lets go.
@Herald Unbound: Yes. That is what happens. Thank you for going so far.
You cannot feel your fingers until dinner time. You are not ashamed of the seven. But you know something now that you did not know before. You could give it everything that you have, and it would not be any warmer. There would only be two of you out in the snow.
""", {'world_flags.herald_three': True, 'world_flags.herald_pitied': True, 'health': -8, 'attributes.constitution': 1,
      'run_history': "Held the Herald's hand for a count of seven"}),
])

(SCENES / 'herald.json').write_text(json.dumps(scenes, indent=2, ensure_ascii=False) + '\n')


# ------------------------------------------- the doors, in other files

def edit(name, change):
    """Changes one scene in whichever file holds it."""
    for path in SCENES.glob('*.json'):
        data = json.loads(path.read_text())
        for s in data:
            if s['sceneId'] == name:
                change(s)
                path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
                return
    raise KeyError(name)


def put(s, before, *choices):
    """Adds choices ahead of the first whose id starts with [before]."""
    mine = {c['id'] for c in choices}
    s['choices'] = [c for c in s['choices'] if c['id'] not in mine]
    at = next(i for i, c in enumerate(s['choices']) if c['id'].startswith(before))
    s['choices'][at:at] = choices


def visit(id, road, need, label, to, after, preview):
    return {'id': id, 'label': label, 'condition': f"flags.road_to == '{road}' && {need}", 'preview': preview,
            'aftermath': after, 'outcomeSuccessNode': to, 'effects': {}}


def crossroads(s):
    one = ('Take the last room at the inn. It is late', 'herald_one', 'The landlady gives you a candle, and tells you which stair creaks.',
           'A bed, and a door that shuts.')
    put(s, 'road_on',
        visit('road_herald_1', 'event4_cough', 'flags.herald_one == false', *one),
        visit('road_herald_1b', 'event5_kings_health', 'flags.herald_one == false', *one),
        visit('road_herald_2', 'event6_strange_sails', 'flags.herald_one == true && flags.herald_two == false',
              'Draw yourself some water from the well', 'herald_two', 'The rope is stiff, and very cold for the time of year.',
              'Nobody else seems to be thirsty.'),
        visit('road_herald_3', 'event7_omens', 'flags.herald_one == true && flags.herald_three == false',
              'Get up before the others, and see who is standing in the road', 'herald_three',
              'You take your boots out with you, so as not to wake them.', 'You know that voice.'))


def parley(s):
    put(s, 'legion_parley_mask', {
        'id': 'legion_parley_step',
        'label': '"You were left on a step. They were not. Take yourself off mine"',
        'condition': 'flags.herald_pitied == true',
        'preview': 'It told you something once, at a crossroads.',
        'aftermath': tidy("""
The mask does not move. But behind it, all along the front rank, there is a small sound. It is ice, when somebody steps on it.
@Herald Unbound: You remembered that.
@You: Somebody ought to.
It turns its head, and looks back over its shoulder at the fields. You have the strangest idea. You think that it is looking to see if anybody is coming.
@Herald Unbound: I shall still knock.
@You: I know. And I shall still not open.
@Herald Unbound: Until the bell, then. You may have until the bell. I shall keep the small ones back until you are off the bridge. It is no more than manners.
You walk the ninety paces. Nothing says your name. When you reach the bank, Iska is holding her slate against her chest with both arms.
@Iska: What did you _say_ to it? They've stopped. The whole front of them. They've stopped to let you by.
"""),
        'outcomeSuccessNode': 'event7_evacuation',
        'effects': {'health': 10, 'reputation.honor': 1,
                    'run_history': 'Spoke to the Herald Unbound about a step in the snow, and still said no'},
    })
    recall(s,
        {'when': 'flags.herald_let_in == true', 'after': '@Herald Unbound: Nothing you have not already given',
         'text': '@Herald Unbound: But then, you opened to me once before. It was a small room, at the end of a passage. '
                 'You did not even ask my name.'},
        {'when': 'flags.herald_told_home == true', 'after': '@Herald Unbound: Nothing you have not already given',
         'text': '@Herald Unbound: I have thought about what you told me, at the well. About the coat. I have told the others. '
                 'We should all like to see it.'},
    )


def names(s):
    put(s, 'demon_name_unknown', {
        'id': 'demon_name_herald',
        'label': '"There was a child who was sent out for wood, and they dropped the bar"',
        'condition': 'flags.herald_pitied == true && flags.demon_named_herald == false',
        'preview': 'The first of all of them. Somebody ought to say it.',
        'aftermath': tidy("""
You say that there was snow. You say that each of them thought that one of the others had let him in.
Somebody at the back wants to know what he was called. You do not know. He did not know either. He had said it all night, and it wore out.
It is very quiet in the barn. Then somebody knocks.
Three knocks, and a wait. It is not loud.
Nobody screams. They look at the door, and they look at you. You go and stand on your side of it, and you put your palm flat on the wood.
_We heard you,_ you say. _We know that you are there. You were only small, and it was not your fault, and somebody should have come._
You do not lift the bar.
There is a long wait. You can hear two hundred people not breathing. And then, from quite low down, about as high as your belt, you hear somebody sit down on the step, and sigh, like a child who has been told at last that it can stop.
The knocking does not come again, that night or any other.
@Tilde: What shall I put?
@You: Put that he was here. Put that we were late.
"""),
        'outcomeSuccessNode': 'event8_names',
        'effects': {'world_flags.demon_named_herald': True, 'world_flags.demon_names_spoken': True, 'health': 10,
                    'reputation.honor': 2, 'run_history': 'Told the Herald, through a shut door, that somebody had heard it'},
    })


def recall(s, *memories):
    s['remembers'] = [r for r in s.get('remembers', []) if 'herald_' not in r['when']] + list(memories)


def omens(s):
    recall(s, {'when': 'flags.herald_told_town == true', 'after': 'Cawdle Cross is where the grain road',
               'text': '_A town with a bell, where the grain road meets the river._ You had been told about it, down a well. '
                       'You count the doors as you go in. You stop at sixty.'})


def last_road(s):
    recall(s, {'when': 'flags.herald_told_shut == true', 'after': '@Iska: So. One stroke of the bell',
               'text': '@You: She is right. I asked it once. It cannot do a thing about a door that somebody means to keep shut.'})


edit(ROAD, crossroads)
edit('event7_omens', omens)
edit('event7_last_road', last_road)
edit('event7_parley', parley)
edit('event8_names', names)
print(len(scenes), 'scenes,', sum(len(s['narrative'].split()) + sum(
    len((c['aftermath'] + ' ' + c.get('aftermathFailure', '')).split()) for c in s['choices']) for s in scenes), 'words')
