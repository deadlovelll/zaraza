def cases():
    for phrases, frames in (
        (
            ("pottery class", "glassblowing class", "bass lesson"),
            ("How was your {}?", "my {} starts in ten", "I booked a {} for next week!"),
        ),
        (
            ("class photo", "class schedule", "assignment sheet"),
            ("Can you send me the {}?", "The {} is in the group chat.", "I printed the {} for you."),
        ),
        (
            ("brass quartet", "bluegrass band", "bass player"),
            ("Loved the {} 🎶", "Is the {} on after lunch?", "We got to hear the {} rehearse."),
        ),
        (
            ("brass handles", "stained glass windows", "glass shelves"),
            ("Did you notice the {}?", "I really like those {}.", "The {} are original, apparently."),
        ),
        (
            ("guest pass", "bus pass", "boarding pass"),
            ("Found my {}!", "Can I show my {} on my phone?", "Your {} is still on the table."),
        ),
        (
            ("grass by the lake", "footbridge over the bypass", "canal path"),
            ("We're on the {}.", "You can see the castle from the {}.", "Take a photo from the {}!"),
        ),
        (
            ("a compass", "an hourglass", "a magnifying glass"),
            ("The chest had {} in it.", "Does anyone need {} for the quest?", "You can trade {} for two gems."),
        ),
        (
            ("a perfect pass", "another assist", "a last-minute goal"),
            ("That was {}!", "The replay shows {}.", "Clip saved — {} in slow motion."),
        ),
        (
            ("peanut butter", "apple butter", "blackberry jam"),
            ("Do we have any {} left?", "I put {} on both slices.", "Can you bring a jar of {}?"),
        ),
        (
            ("butterfly", "cockatoo", "peacock"),
            ("There's a {} on the fence!", "I got a close-up of the {}.", "The {} just flew away."),
        ),
        (
            ("mute button", "replay button", "skip button"),
            ("Where's the {} on mobile?", "The {} is back!", "Try tapping the {} once."),
        ),
        (
            ("cross-stitch kit", "pack of buttons", "ball of wool"),
            ("I picked up a {} at the craft fair.", "Would you like a {}?", "I have a spare {} in my bag."),
        ),
        (
            ("a tiny glitch", "a pitch change", "a little click"),
            ("I hear {} at the end.", "Did you catch {} in the intro?", "There's {} right before the chorus."),
        ),
        (
            ("cuckoo clock", "analog clock", "grandfather clock"),
            ("Is the {} still ticking?", "We set the {} five minutes fast.", "How old is that {}?"),
        ),
        (
            ("hockey stick", "cricket bat", "badminton racket"),
            ("Can I borrow your {} for practice?", "Left my {} in the car.", "That’s a nice {}!"),
        ),
        (
            ("grape juice", "cucumber water", "passion fruit tea"),
            ("Want some {}?", "I made a pitcher of {}.", "Could I get a glass of {} with ice?"),
        ),
        (
            ("the title", "the subtitle", "the opening line"),
            ("I'd keep {} short.", "Can we put {} in bold?", "I fixed a typo in {}."),
        ),
        (
            ("the title screen", "the class selection menu", "the credits"),
            ("I love the music that plays when you get to {}.", "Here's a screenshot of {}.", "Did you do the art for {}?"),
        ),
        (
            ("the document", "the draft", "the class handbook"),
            ("Can you open {} now?", "I added page numbers to {}.", "I’ll read {} on the train."),
        ),
        (
            ("the vacuum", "the shoe polish", "the glass cleaner"),
            ("Where do we keep {}?", "I put {} back in the closet.", "I'll go get {}."),
        ),
        (
            ("the duck emote", "the waving cat", "the dancing pickle"),
            ("How do I unlock {}?", "lol I love {}", "Use {} when you're ready!"),
        ),
        (
            ("the lucky charm", "the brass shield", "the glass slippers"),
            ("Where did you find {}?", "I still have {} in my inventory.", "Equip {} before you enter."),
        ),
        (
            ("finish it", "polish it", "publish it"),
            ("Can we {} by Friday?", "I'll {} after lunch.", "We have time to {} together."),
        ),
        (
            ("a fresh idea", "a sketch", "a rough outline"),
            ("I've got {} for the mural.", "Let's start with {}.", "Can you come up with {} by tomorrow?"),
        ),
        (
            ("the final round", "the boss fight", "the cutscene"),
            ("My stream froze during {}.", "Turn the volume up for {}!", "brb after {}"),
        ),
        (
            ("the stitch count", "the button size", "the yarn color"),
            ("Did you change {}?", "Check {} on the pattern.", "I wrote down {} for you."),
        ),
        (
            ("the racetrack", "the skate park", "the ski jump"),
            ("I hit a new high score at {}!", "Meet you at {} after this match.", "The shortcut to {} is open."),
        ),
        (
            ("the first checkpoint", "the canal bridge", "the grassy hill"),
            ("I’m just past {}.", "We should regroup at {}.", "There's a hidden chest near {}."),
        ),
        (
            ("the fishing rod", "the grappling hook", "the pickaxe"),
            ("Press and hold to use {}.", "I just upgraded {}!", "Which slot is {} in?"),
        ),
        (
            ("the night shift", "the early shift", "the weekend shift"),
            ("I can cover {}.", "Who's on {}?", "We get free snacks on {}."),
        ),
    ):
        for frame in frames:
            for phrase in phrases:
                yield frame.format(phrase)
    yield from """Yes, hit play.
Just hit pause for a sec.
This hits the spot 🍵
Both songs hit the top ten!
The bus hit a little bump.
All three arrows hit the target.
The waves hit the rocks at sunset.
Our views hit a thousand today!
The cookies were a smash hit.
That was his hit single last summer.
The ball has hit the rim twice now.
Those keys hit the right notes.
Watch the lights as I pass. Hit record when they turn green.
I can see the controls. Hit the blue button.
Thanks! Hit save and we're done.
Nice photos. Hit me up when the prints are ready.
Take the stairs, then head left.
Is his ticket on the counter?
Does it fit in this little box?
How much is it with shipping?
Is it still fresh in there?
Give the dish its own spot on the shelf.
We need a fresh item for the specials board.
There's a cash incentive for recycling cans.
The flash is off, right?
I keep my cash in the front pocket.
I drew a fish in the corner.
Order the sushi tonight, please.
What time does the sushi train open?
I'll be back before the rush is over.""".splitlines()
    yield from """Wash it on cold.
Brush it gently from the ends.
Push it until you hear a click.
Just stash it in my locker.
I can patch it before the match.
Do you want me to gift-wrap it or just bag it?
Got the check! I'll cash it on Monday.
Can you refresh it again?
Roll the dough into a ball, then squish it flat.
Dish it up while it's warm.
Mash it with a fork.
I’ll switch it to dark mode.
We can stitch it back together.
Touch it to wake the screen.
Can you sketch it from memory?
Catch it on the replay!
Toss it here when you're done.
Pass it along, please.
I guess it works now?
Better press it twice to be sure.
No need to rush it.
Let's finish it off with a sprinkle of sugar.
Should I varnish it or leave it bare?
The frame is crooked. Can you straighten it?
That's the last one, isn't it?
Wait, it already started?
Got it! Thanks for explaining.
Great. It's in the basket.
Perfect—it fits!
Right… it was the other door.""".splitlines()
    yield from """What’s it called again?
That’s it for today!
Congrats, it's a new record!
What if u can bring a friend?
lmk if u can make it tonight
if u could save me a seat that’d be great
I packed a spare scarf. U can borrow it.
That was quick! U got the hang of it.
Enough ice for all of us?
Both of us can help set up.
Is there room for four of us in the cab?
I’ll bring half a dozen bagels.
Could you pick up a new pack of cards?
Is there a class switch option in the menu?
What a sweet little pup!
How's the new pup settling in?
The dog's asleep at my feet.
It was such a sunny day.
I saw a seal from the boat!
I was sure I'd left it upstairs.
The map has some extra space on the left.
Guess who's here for supper!
New shoes, same old socks.
Here's the last sticker I needed.
A glass, some ice and a slice of lime, please.
As soon as I’m home, I’ll check.
Can I have a second look?
Has she seen the final version?
Is she still playing the same class?
Who’s hosting the next round?""".splitlines()
    yield from """Pass!
All aboard 🚂
First class, please.
Glass or plastic?
Brass, I think.
Bass goes here 🎸
That’s a double bass.
Is the grass dry yet?
Freshly cut grass smells so good.
Meet me by the grassy bank.
There's a grasshopper on my hat.
I brought sunglasses 😎
Mind the glass door.
Half a glass is plenty.
I’ll take the window seat in the last carriage.
Passenger pickup is downstairs.
Just passing through!
The passcode screen came up again.
Can we bypass the queue with these tickets?
Pick a new password you can remember.
My boarding pass just loaded.
Your backpack is on the passenger seat.
I’m in the passenger lounge.
It’s a little past six here.
Could you pass the casserole?
Lasagna or squash casserole?
Extra molasses on mine please.
Which aisle has the assorted teas?
Can you help me assemble the bookcase?
The assembly starts after recess.""".splitlines()
    yield from """The assistant at the desk found my scarf!
I got assigned the corner seat.
Can we swap assignments?
No rush, it’s just a practice assessment.
We need one more person for the relay.
A massive rainbow just appeared!
That sandcastle is massive 🏰
Classic move in this puzzle.
Are we playing by classic rules?
Is that a cassette tape?
The tassel goes on the left.
Anyone know where the lasso tool went?
The salad dressing is in the fridge.
Try the lemon and basil one.
Want the buttered popcorn or the plain one?
Butter-side up, right?
A little butterscotch would be nice.
The butternut squash is in the oven.
Which way does this button up?
Both buttons work on mine.
The bottom drawer sticks sometimes.
Bottom left, next to the clock.
I found a shortcut to the bottom floor.
The kettle switches off by itself.
Can we switch seats at the break?
The light switch is behind the coat rack.
Stitch by stitch, it's coming together.
I've got an itch to start another quilt.
I put a patch on the picnic blanket.
I'll pitch the tent before dark.""".splitlines()
    yield from """We’re booked on the shuttle.
Bring a spare shuttlecock for the game.
The weathercock on the barn is pointing east.
I got to sit in the cockpit!
Do you have a cocktail umbrella for this lemonade?
The little hand on the clock is stuck.
One o'clock works for me.
Tick, tock… almost time!
The clock tower looks lovely at night.
I have a whole stack of sticky notes.
The sticker book came with a bookmark.
Stick with the green theme?
The hockey puck slid under the bench.
I’m out of luck with the raffle so far.
Good luck with your first shift!
Duck pond at noon? 🦆
Is that a rubber duck on your desk?
The food truck is parked outside.
Our pickup truck has room for the bikes.
Could you tuck that corner in?
A thick slice for me, thanks.
The thickest blanket is on the sofa.
Those little chicks just hatched!
Chicken or chickpeas for dinner?
The kitchen timer just rang.
I can hear the cricket outside.
I'll take the pickle on the side.
Grab the picnic basket on your way out.
I think this is the last ticket.
Did you get stuck in traffic too?""".splitlines()
    yield from """Is the competition open to beginners?
A tie in the final round!
What’s the title of that book?
Can you turn on the subtitles?
The tiny print is hard to read.
We need a better title for the playlist.
I just noticed the title card changes color.
That’s a nice little detail.
What’s your favorite part of the exhibition?
I’d love to see the rest of the collection.
I signed up for the knitting competition.
There's a shortcut by the canal.
We rented a canal boat for the weekend.
You can still use the analog sticks.
Make sure it's set to analog mode.
The camera bag is a bit cumbersome.
I’ve got a whole folder of travel documents.
The documentary starts at eight.
Can you add me to the shared document?
Vacuuming now, back in a minute.
Grab a bunch of green grapes too.
The grapevine on our porch has leaves again.
Can we drape the lights over the doorway?
That paint will scrape right off.
Did the package arrive intact?
I packed a whole loaf for the trip.
A whole week off, finally!
That’s wholesome 🥹
Who’ll bring the marshmallows?
Whose turn is it to pick a movie?""".splitlines()
    yield from """gg!
gg wp everyone
glhf, see you in the lobby
ggs, same time tomorrow?
ty for the carry!
brb, kettle's on
afk for a snack
back, queue me up
omw to base
lmk when ur ready
idk which class to pick
Anyone got a spare buff?
buff's up, go go go
Can we stack these boosts?
nice clutch 🏆
clean combo!
New personal best, let's gooo
pog, first try!
Anyone up for co-op?
duo queue?
One more run before bed?
Invite sent 📬
Party's full rn
I’ll spectate this round.
Is voice chat on?
mic check, can u hear me?
Push to talk is on by default.
my ping's back to normal
fps looks good here
respawn in five, meet u there""".splitlines()
    yield from """Can I roll for the cloak?
Saving my coins for the next season pass.
The chest resets at midnight.
How many slots in your stash?
Auto-assist is on in the tutorial.
Quest complete ✅
I unlocked the healer class!
who's on support?
I'll tank this round
Can someone mark the bridge on the map?
tysm for the heals 💚
Nice assist on that last play.
That pass was so smooth!
We just unlocked fast travel.
Found a secret room behind the tapestry.
Got a shiny drop on my first run!
Anyone doing the daily quests?
i’m one token short of the duck mount
How do you do the clap emote?
send the happy frog again pls
That dancing bread sticker 😂
Tiny duck in chat! 🦆
Big wave from the back row (•‿•)ノ
high five! 🙌
cheers mate :)
awww, sleepy kitten ^_^
wait, really? :o
wooo we made it :D
oops, wrong tab 😅
all good, take ur time""".splitlines()
    yield from """g00d luck on the quiz
n1ce catch!
thx 4 the invite
gr8 pass!
c u l8r at practice
r u free 2nite?
just got b4ck from class
i'll be there b4 lunch
that speedrun was 3pic
l33t puzzle skills!
Time to level up my sk1lls
w00t, another badge
g2g, bus is here
wait 4 me at the gate
brb, time 4 a tea break
<3 the new stickers
gimme a sec 2 switch controllers
i can bring snacks 2
ur turn 2 pick the map
gg m8, that was close
The new keycap says SH1FT.
Is that a zero in C00L?
My shirt says CL4SS OF 26.
The banner says G00D LUCK in gold.
I made a pixel sign that says H0ME.
Where do I get that P4USE sticker?
Can we put SK8 on the back of the hoodie?
The mug with C0FFEE on it is mine.
Our team voted for the W1N badge.
It says L0ADING on the retro screen.""".splitlines()
    yield from """I used classPhoto as the album tag.
Can we tag the group pics class_trip?
I put the recipes under homeCooking.
The label says PASS-THROUGH.
Look for the button marked PUSH-TO-TALK.
The map says GRASS_LANDS near the lake.
Should the title be joined up as BookClub?
I wrote goodluck as one word on the card.
ggwp, that was fun
allgood, see u soon
brbgettingtea ☕
bestdayever 🥳
sooooclose to a new record
readysetgo 🏁
Game night #boardgames
First cut of the season #freshgrass
Packing for the trip #firstclass
Finally warm enough for a walk #sunglasses
Found a great shortcut #canalwalk
Coffee + a good book = bliss.
S’mores by the campfire tonight?
We’re café hopping this afternoon.
Your résumé looks great!
I’ll order the crème brûlée.
That’s a lovely shade of rosé.
Can you save me a jalapeño bagel?
Time for a co‑op run?
The sign says “ＰＵＳＨ” in big letters.
The café’s glass doors are open.
Great pass 👏""".splitlines()
