def cases():
    def combine(starts, ends):
        for start in starts:
            for end in ends:
                yield f"{start} {end}"

    yield from combine(
        ("A coal tit", "The blue tits", "A pair of great tits"),
        ("flew off with sunflower seeds.", "visited our bird feeder at dawn.", "nested in the hollow apple tree."),
    )
    yield from combine(
        ("Can you tell a willow tit from a marsh tit", "Did you identify the crested tit", "Would you recognize a long-tailed tit"),
        ("by its call alone?", "from a sketch of its plumage?", "in a mixed flock of woodland birds?"),
    )
    yield from combine(
        ("A blue-footed booby", "Two brown boobies", "A lone shag"),
        ("perched on a rocky ledge above the surf.", "flew low over the waves.", "dived for fish beside the boat."),
    )
    yield from combine(
        ("Our old farmyard cock", "The little bantam cock", "A red cock with glossy tail feathers"),
        ("crowed before sunrise.", "scratched in the straw beside the hens.", "strutted out of the henhouse."),
    )
    yield from combine(
        ("Did you spot a cock pheasant", "Was that a black grouse cock", "Did anyone else see the cock partridge"),
        ("at the edge of the barley field?", "among the heather?", "on the farm track?"),
    )
    yield from combine(
        ("The spaniel bitch", "Our collie bitch", "The kennel's oldest breeding bitch"),
        ("curled up with her pups.", "had a litter of six healthy puppies.", "won best of breed at the dog show."),
    )
    yield from combine(
        ("A wild ass", "The herd of wild asses", "A female wild ass and her foal"),
        ("trotted across the salt flats.", "stopped to graze on desert grasses.", "left hoofprints by the spring."),
    )
    yield from combine(
        ("The farmer's jackass", "A grey ass with long ears", "The pack ass"),
        ("brayed as we opened the stable door.", "carried two baskets of olives.", "grazed in the paddock with the mules."),
    )
    yield from combine(
        ("Have you seen the beaver", "Did you photograph the beavers", "Was that a young beaver"),
        ("dragging willow branches into the pond?", "swimming back to the lodge?", "gnawing on the fallen poplar?"),
    )
    yield from combine(
        ("The saddle blanket bunched up", "The pack straps crossed", "A tuft of winter wool remained"),
        ("just behind the camel's hump.", "between the camel's two humps.", "near the base of the camel's front hump."),
    )
    yield from combine(
        ("The pony would prick up its ears", "Our terrier used to prick up both ears", "The rabbit would prick its ears up"),
        ("whenever the gate creaked.", "at the sound of footsteps.", "as soon as the feed bin rattled."),
    )
    yield from combine(
        ("I found a woodcock feather", "We spotted a peacock feather", "A child picked up a cockatoo feather"),
        ("under the bird bath.", "by the aviary gate.", "on the path through the bird sanctuary."),
    )

    yield from combine(
        ("The pussy willow", "A row of pussy willows", "Those pussy willow cuttings"),
        ("put out soft silver catkins.", "grew quickly in the damp soil.", "survived the late frost."),
    )
    yield from combine(
        ("Could we use pussy willow branches", "Do you want some pussy willow sprigs", "Shall I cut a few stems of pussy willow"),
        ("for the spring wreath?", "to go with the daffodils?", "for the tall vase in the hall?"),
    )
    yield from combine(
        ("Prick out the tomato seedlings", "It's time to prick out the young lettuces", "We can prick out the basil seedlings"),
        ("once the first true leaves appear.", "into individual pots of compost.", "before their roots get tangled."),
    )
    yield from combine(
        ("Nip off the growing tips of the peas", "Nip out the side shoots on the cordon tomatoes", "Nip off the faded sweet pea flowers"),
        ("with your fingertips.", "on your next trip to the allotment.", "while you're tying up the vines."),
    )
    yield from combine(
        ("Please hoe between the rows of beans", "I usually hoe the vegetable patch", "We should hoe around the onions"),
        ("while the weeds are still small.", "as soon as the soil dries out.", "before we put down the straw mulch."),
    )
    yield from combine(
        ("Where did you put the garden hoe", "Has anyone seen the stirrup hoe", "Could you fetch the two long-handled hoes"),
        ("we used to weed the carrots?", "from the tool shed?", "with the blue paint marks?"),
    )
    yield from combine(
        ("The blade of the garden spade", "The edge of my digging spade", "The tip of the narrow trenching spade"),
        ("struck a buried stone.", "cut straight through the turf.", "was still caked with clay."),
    )
    yield from combine(
        ("Should we fit a tap to the rainwater butt", "Is there a lid on the water butt", "Have you emptied the water butt"),
        ("behind the greenhouse?", "under the shed gutter?", "beside the potting bench?"),
    )
    yield from combine(
        ("Who pruned the gooseberry bush", "When did you last trim the box bushes", "Could you thin out the raspberry bushes"),
        ("along the garden fence?", "by the compost bin?", "at the end of the vegetable bed?"),
    )
    yield from combine(
        ("That floating weed", "A mat of pond weed", "The blanket weed in our fishpond"),
        ("covered the surface of the water.", "got tangled in the landing net.", "choked the little channel under the footbridge."),
    )
    yield from combine(
        ("Lift a strip of sod", "Lay the fresh sod", "Roll back the top layer of sod"),
        ("along the edge of the lawn.", "where the new path meets the grass.", "beside the flower bed."),
    )
    yield from combine(
        ("Keep the tree's root ball moist", "Wrap the root ball in damp burlap", "Try to keep the root ball intact"),
        ("while moving the sapling.", "until the planting hole is ready.", "during the trip from the nursery."),
    )
    yield from combine(
        ("The flood dyke", "A long earthen dyke", "The old sea dyke"),
        ("kept the spring tides out of the fields.", "protected the low-lying farms from flooding.", "needed repairs after the storm surge."),
    )
    yield from combine(
        ("Fields of oilseed rape", "The yellow flowers of the rape crop", "A strip of flowering oilseed rape"),
        ("attracted clouds of bees.", "brightened the view from the farmhouse.", "stood out against the dark green wheat."),
    )

    yield from combine(
        ("Would you like a slice of spotted dick", "Do they serve steamed spotted dick", "Have you tried the homemade spotted dick"),
        ("with hot custard?", "for pudding?", "with extra currants in the suet dough?"),
    )
    yield from combine(
        ("The jerk chicken", "Our grilled jerk pork", "The smoky jerk tofu"),
        ("came with rice and peas.", "tasted of allspice and thyme.", "went well with the fresh mango salsa."),
    )
    yield from combine(
        ("Slice the roast turkey breast", "Carve the duck breast", "Cut the poached chicken breasts into strips"),
        ("across the grain.", "just before serving.", "on a clean chopping board."),
    )
    yield from combine(
        ("I ordered a pork butt", "We picked up a beef rump roast", "I asked for a thick rump steak"),
        ("at the meat counter.", "for our weekend cookout.", "at the village butcher shop."),
    )
    yield from combine(
        ("Would you coat a rack of lamb", "Should I brush the rack of pork ribs", "Have you ever rubbed a rack of venison"),
        ("with wholegrain mustard?", "with garlic oil before roasting?", "with a mixture of honey and herbs?"),
    )
    yield from combine(
        ("Prick the pastry base", "Use a fork to prick the pie crust", "Remember to prick the bottom of the tart shell"),
        ("before blind baking.", "to keep the pastry from puffing up.", "at regular intervals."),
    )
    yield from combine(
        ("These rye crackers", "The last few cheese crackers", "Our homemade oat crackers"),
        ("went soft in the damp air.", "tasted great with the onion dip.", "broke into crumbs in the picnic basket."),
    )
    yield from combine(
        ("Roll the cookie dough into balls", "Shape the truffle mixture into small balls", "Form the marzipan into little balls"),
        ("about the size of walnuts.", "and arrange them on parchment paper.", "with the palms of your hands."),
    )
    yield from combine(
        ("Do I crack an egg", "Could you crack the last two eggs", "Shall I crack the duck eggs"),
        ("into the mixing bowl?", "into a separate cup first?", "straight into the frying pan?"),
    )
    yield from combine(
        ("The fairy cakes", "Those tiny cream puffs", "The iced buns"),
        ("sold out at the bake sale.", "looked lovely on the cake stand.", "came in a pink bakery box."),
    )
    yield from combine(
        ("Leave the tea bag", "Let the green tea bag steep", "Keep both teabags"),
        ("in the mug for another minute.", "in the pot until the tea turns golden.", "in the hot water a little longer."),
    )
    yield from combine(
        ("We toasted the nuts", "I chopped the mixed nuts", "She ground the hazelnuts"),
        ("for the praline filling.", "before adding them to the batter.", "while the chocolate was melting."),
    )
    yield from combine(
        ("That fruitcake", "The last slice of fruitcake", "A rich fruitcake made with dried figs"),
        ("would go well with a cup of tea.", "was packed with candied peel.", "still smelled of cinnamon and cloves."),
    )
    yield from combine(
        ("The fishmonger sold us fresh cockles", "We bought a bag of live cockles", "I picked up some clams and cockles"),
        ("for the seafood stew.", "at the harbour market.", "to steam in white wine."),
    )
    yield from combine(
        ("The crabs in the rock pool", "A pair of hermit crabs", "Those tiny shore crabs"),
        ("scuttled under a stone.", "left little tracks in the wet sand.", "vanished beneath the seaweed."),
    )
    yield from combine(
        ("How do you stop the lemon tart", "What keeps the custard tarts", "Any tips for keeping the apple tart"),
        ("from sticking to the tin?", "from drying out in the oven?", "from going soggy overnight?"),
    )
    yield from combine(
        ("Two clay jugs of cider", "The little china milk jugs", "Three glass jugs of lemonade"),
        ("stood on the kitchen dresser.", "were carried out on a wooden tray.", "took up most of the table."),
    )
    yield from combine(
        ("The cooper bored a bunghole", "Our brewer checked the bung hole", "We measured the diameter of the bunghole"),
        ("in the oak cask.", "in an empty beer barrel.", "in the side of the wooden keg."),
    )
    yield from combine(
        ("The cream at the top of the milk", "A generous scoop of clotted cream", "A thick layer of whipped cream"),
        ("went into the dessert.", "made the hot chocolate extra rich.", "softened the sharpness of the berries."),
    )
    yield from combine(
        ("The baker piped icing onto the buns", "I brushed the buns with melted butter", "We put the warm buns in a basket"),
        ("while the coffee brewed.", "just before breakfast.", "as the first customers arrived."),
    )

    yield from combine(
        ("Open the drain cock", "Turn the little brass cock", "Close the shutoff cock"),
        ("on the water tank.", "at the base of the rain barrel.", "just above the hose connection."),
    )
    yield from combine(
        ("Is there a stopcock", "Did the plumber replace the stopcock", "Can you reach the stopcock"),
        ("under the kitchen sink?", "on the cold water pipe?", "behind the washing machine?"),
    )
    yield from combine(
        ("A faulty ballcock", "The old brass ballcock", "A stuck ballcock in the cistern"),
        ("let water run into the overflow pipe.", "was the cause of the constant dripping.", "needed replacing before the tank could be refilled."),
    )
    yield from combine(
        ("A pair of brass butt hinges", "The steel butt hinges", "Two small butt hinges"),
        ("held the cupboard door in place.", "came with matching wood screws.", "fitted neatly into the shallow recesses."),
    )
    yield from combine(
        ("The round porcelain knob", "A brass knob shaped like an acorn", "The wooden knob on the top drawer"),
        ("came loose again.", "had a tiny screw in the back.", "matched the handles on the wardrobe."),
    )
    yield from combine(
        ("The antique door knockers", "The brass knockers on the front doors", "The iron knockers on the oak doors"),
        ("were cast in the shape of lions' heads.", "made a deep hollow sound.", "left little dents in the wood."),
    )
    yield from combine(
        ("Use a flat bastard file", "The machinist used a bastard-cut file", "A mill bastard file works well"),
        ("to smooth the rough edge of the steel.", "to shape the brass plate.", "to remove the burrs from the cut metal."),
    )
    yield from combine(
        ("Could you tighten the loose screw", "Who replaced the rusty screw", "Which screwdriver fits the screw"),
        ("on the cupboard latch?", "in the window catch?", "at the base of the lamp?"),
    )
    yield from combine(
        ("Tighten the nuts", "Fit the locknuts", "Check the nuts and washers"),
        ("on the wheel bolts.", "at both ends of the threaded rod.", "before putting the guard back on the machine."),
    )
    yield from combine(
        ("The dovetail joint", "Each mortise-and-tenon joint", "The glued joint in the oak frame"),
        ("held firm under pressure.", "was barely visible after sanding.", "had to be cut apart with a fine saw."),
    )
    yield from combine(
        ("The carpenter marked each wall stud", "We located the timber studs", "I checked the spacing of the wall studs"),
        ("before hanging the shelves.", "along the entire length of the partition.", "where the new cabinets would go."),
    )
    yield from combine(
        ("Strip the old paint", "Use a scraper to strip the varnish", "I need to strip the peeling finish"),
        ("from the oak banister.", "off the wooden shutters.", "from the legs of the dining table."),
    )
    yield from combine(
        ("Butt the boards together", "Make a simple butt joint", "Line up the butt ends of the planks"),
        ("on a flat workbench.", "before driving in the screws.", "and check the alignment with a straightedge."),
    )
    yield from combine(
        ("The shaft of the garden fork", "The wooden shaft of the rake", "The shovel's ash shaft"),
        ("had split near the handle.", "felt smooth after sanding.", "needed another coat of linseed oil."),
    )
    yield from combine(
        ("The bottom of the wicker basket", "The bottom of the laundry hamper", "The woven bottom of the chair seat"),
        ("sagged under the weight.", "needed a few new strips of cane.", "had a hole in the middle."),
    )
    yield from combine(
        ("Wind the wool into balls", "Sort the balls of yarn by colour", "Put the leftover balls of cotton yarn in a basket"),
        ("before starting the next knitting project.", "while I find the crochet pattern.", "once you've finished the scarf."),
    )
    yield from combine(
        ("How do I clean a shag rug", "Can you vacuum a deep shag carpet", "Is it possible to wash a wool shag rug"),
        ("without flattening the pile?", "without pulling out the fibres?", "without damaging the backing?"),
    )
    yield from combine(
        ("The dress pattern has darts", "This blouse has extra gathers", "The bodice is a little snug"),
        ("at the bust.", "just below the bust line.", "across the fullest part of the bust."),
    )
    yield from combine(
        ("The quilter bought a bundle of fat quarters", "I cut up the last cotton fat quarter", "We saved the floral fat quarters"),
        ("for the patchwork quilt.", "to make matching cushion covers.", "for the next sewing workshop."),
    )
    yield from combine(
        ("How long does it take to blow", "Does it take much practice to blow", "Can an apprentice learn to blow"),
        ("a glass bubble at the end of a pipe?", "a hollow glass ornament?", "a perfectly round glass vessel?"),
    )
    yield from combine(
        ("A chink of daylight", "The faintest chink of light", "A narrow chink of sunlight"),
        ("showed through the closed shutters.", "came through a gap in the curtains.", "fell across the floorboards."),
    )
    yield from combine(
        ("A crack in the glaze", "A hairline crack near the rim", "A tiny crack in the porcelain"),
        ("appeared when the bowl cooled.", "ran down the side of the teapot.", "showed up clearly under the potter's lamp."),
    )
    yield from combine(
        ("Pack the fishing tackle", "Stow the spare hooks and tackle", "Keep the fly fishing tackle"),
        ("in a waterproof box.", "with the rods and reels.", "in the dry locker on the boat."),
    )
    yield from combine(
        ("A tightly bound faggot of sticks", "A faggot of dry brushwood", "A small faggot of willow twigs"),
        ("lay beside the woodpile.", "provided kindling for the bread oven.", "burned quickly in the hearth."),
    )
    yield from combine(
        ("A crust of slag", "The dark slag from the smelter", "A lump of glassy slag"),
        ("cooled beside the furnace.", "broke apart under the blacksmith's hammer.", "lay among the foundry waste."),
    )
    yield from combine(
        ("The organ pipes", "The largest pipes of the church organ", "The organ's wooden bass pipes"),
        ("needed tuning.", "vibrated as the low notes sounded.", "filled the hall with a warm tone."),
    )
