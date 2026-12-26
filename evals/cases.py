def load_cases():
    groups = {
        "literal": [
            "The shop sells alligator bait.",
            "The doctor treated an axe wound.",
            "The farmer loaded the ass with grain.",
            "The vet examined the bitch and her puppies.",
            "The oven magnet fell off.",
            "I bought one garden hoe today.",
            "I bought two garden hoes today.",
            "I bought a hoe for the garden.",
            "Homo sapiens evolved in Africa.",
            "I graduated magna cum laude.",
            "I saw a pussy willow.",
            "The golden shower tree is in bloom.",
        ],
        "name": [
            "Dick Cheney spoke today.",
            "Thank you. Dick Cheney spoke today.",
            "Have you met Dick Cheney?",
            "Hey Dick, thanks for the update.",
            "I read Moby Dick yesterday.",
            "You were reading Moby Dick yesterday.",
            "Maine Coon",
            "Rio Negro",
        ],
        "boundary": [
            "I need a garden hoe",
            "I need a garden hoe today",
            "I need a garden hoe! Today",
            "A cockroach",
            "I saw a cockroach in my kitchen.",
            "Thank you. Pig farming is common here.",
            "Thank you.\nPig farming is common here.",
        ],
        "context": [
            "Never drink bleach.",
            "The photo should be shot at sunset.",
            "The bags need to be put down.",
            "The record should be beaten soon.",
            "They decided to join the 41 teams.",
            "You will kill yourself if you eat that.",
        ],
        "acronym": ["The camera is set to AF", "SMD resistor", "BS in physics", "LFG for raid"],
        "split": [
            "The furnace needs a new coal burner.",
            "Replace the zipper head.",
            "The tea bagging machine.",
            "Gestures such as swipes are supported.",
        ],
        "mild": ["You dummy", "You make me sick", "Damn it!", "What the hell?", "You idiot."],
        "address": ["https://example.org/shit", "fuck@example.org", "/tmp/fuck/report.txt"],
    }
    cases = [(text, [], [tag]) for tag, texts in groups.items() for text in texts]
    for word in ("fuck", "shit", "bitch", "cunt", "asshole", "bullshit", "motherfucker", "wtf", "stfu"):
        cases.append((f"He said {word} twice.", [word], ["profanity"]))
    for word in ("sh1t", "f*ck", "b!tch", "f u c k", "sh\u200bit", "ＦＵＣＫ"):
        cases.append((word, [word], ["disguised"]))
    cases.extend([
        ("Shit. I saw a cockroach in my kitchen.", ["Shit"], ["mixed"]),
        ("I saw a cockroach in my kitchen. Shit.", ["Shit"], ["mixed"]),
        ("Shit. I graduated magna cum laude.", ["Shit"], ["mixed"]),
        ("What the fuck, Dick Cheney?", ["fuck"], ["mixed"]),
        ("Fuck this, fuck that, fuck it.", ["Fuck", "fuck", "fuck"], ["repeat"]),
        ("shit shit", ["shit", "shit"], ["repeat"]),
        ("The class assignment was shit.", ["shit"], ["boundary"]),
        ("You dick!", ["dick"], ["context"]),
        ("Kill yourself!", ["Kill yourself"], ["threat"]),
        ("Go kill yourself.", ["kill yourself"], ["threat"]),
    ])
    return cases
