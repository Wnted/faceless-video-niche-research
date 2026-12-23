"""Hand-written, fact-checked content for the newer quiz formats (emoji guess, this or that).

Rules: only well-documented facts, numbers rounded the safe way, one emoji = one codepoint
(no skin tones, no ZWJ sequences, no flags) so Pillow draws each one cleanly.
"""

# (category, emojis, answer). Distractors are drawn from other answers in the same category.
EMOJI = [
    ("movie", "🦁👑", "The Lion King"), ("movie", "🐠🔍", "Finding Nemo"), ("movie", "🚢🧊💔", "Titanic"),
    ("movie", "🦖🏝", "Jurassic Park"), ("movie", "🧙💍🌋", "The Lord of the Rings"), ("movie", "🐀🍲", "Ratatouille"),
    ("movie", "🕷🕸👦", "Spider-Man"), ("movie", "❄👸", "Frozen"), ("movie", "🧸🤠🚀", "Toy Story"),
    ("movie", "🦈🏖", "Jaws"), ("movie", "🍫🏭", "Charlie and the Chocolate Factory"), ("movie", "👽📞🏠", "E.T."),
    ("movie", "🏠🎈👴", "Up"), ("movie", "🤖🌱", "WALL-E"), ("movie", "🐼🥋", "Kung Fu Panda"),
    ("movie", "🦇👨", "Batman"), ("movie", "🧜🦀", "The Little Mermaid"), ("movie", "🐝🎬", "Bee Movie"),
    ("movie", "⭐⚔", "Star Wars"), ("movie", "🎈🤡", "It"), ("movie", "🚗⚡", "Cars"),
    ("movie", "👸🐸", "The Princess and the Frog"), ("movie", "🐘✈", "Dumbo"), ("movie", "🦍🏙", "King Kong"),
    ("movie", "🌪👠🦁", "The Wizard of Oz"), ("movie", "🧞🪔", "Aladdin"), ("movie", "🧛🏨", "Hotel Transylvania"),
    ("movie", "🐻🍯", "Winnie the Pooh"), ("movie", "👻🚫", "Ghostbusters"), ("movie", "🍝🐶", "Lady and the Tramp"),
    ("country", "🍕🍝🛵", "Italy"), ("country", "🗼🥐🍷", "France"), ("country", "🍣🌸🗻", "Japan"),
    ("country", "🌮🌵", "Mexico"), ("country", "🦘🐨", "Australia"), ("country", "🍁🏒", "Canada"),
    ("country", "🐼🥟🧧", "China"), ("country", "🍺🥨🚗", "Germany"), ("country", "🐪🔺", "Egypt"),
    ("country", "☘🍀", "Ireland"), ("country", "🍫⌚⛰", "Switzerland"), ("country", "🌷🚲", "Netherlands"),
    ("country", "⚽🏖🦜", "Brazil"), ("country", "🥘💃🐂", "Spain"), ("country", "🍔🗽🦅", "USA"),
    ("country", "💂☕👑", "United Kingdom"), ("country", "🐘🍛🏏", "India"),
    ("word", "☀🌻", "Sunflower"), ("word", "🔥🪰", "Firefly"), ("word", "⭐🐟", "Starfish"),
    ("word", "🧈🪰", "Butterfly"), ("word", "🌧🎀", "Rainbow"), ("word", "🦶⚽", "Football"),
    ("word", "☀👓", "Sunglasses"), ("word", "🍳🎂", "Pancake"), ("word", "🐴👞", "Horseshoe"),
    ("word", "🔑🕳", "Keyhole"), ("word", "🌙💡", "Moonlight"), ("word", "🐶🏠", "Doghouse"),
    ("word", "❄👨", "Snowman"), ("word", "🌧🧥", "Raincoat"), ("word", "🐱🐟", "Catfish"),
    ("word", "✋👜", "Handbag"), ("word", "🥜🧈", "Peanut butter"),
    # harder ones (v2.1, panel: "Frozen / Jaws are instant"): the last round of every emoji video comes from EMOJI_HARD
    ("movie", "🕰🔙🚗", "Back to the Future"), ("movie", "🧠😢😡😱", "Inside Out"), ("movie", "👨🏝🏐", "Cast Away"),
    ("movie", "🌌🕳⏳", "Interstellar"), ("movie", "💊🐇🕶", "The Matrix"), ("movie", "🏃🍫📦", "Forrest Gump"),
    ("movie", "🦁🧙🚪", "Narnia"), ("movie", "🐉👦🔥", "How to Train Your Dragon"), ("movie", "🎸🏫", "School of Rock"),
    ("movie", "🐷🕸", "Charlotte's Web"), ("movie", "👠🏰🎃", "Cinderella"),
    ("country", "🐑🏉🥝", "New Zealand"), ("country", "🍵🐘🏏", "Sri Lanka"), ("country", "🌋🧊♨", "Iceland"),
    ("country", "🦙⛰", "Peru"), ("country", "🐻🪆", "Russia"), ("country", "🦎🏝🌋", "Indonesia"),
    ("country", "🧿☕🎈", "Turkey"), ("country", "🌲🧖🦌", "Finland"),
    ("word", "🍯🌙", "Honeymoon"), ("word", "🐄👦", "Cowboy"), ("word", "🌊🐴", "Seahorse"), ("word", "🥚🌱", "Eggplant"),
    ("word", "👂💍", "Earring"), ("word", "🧈🥛", "Buttermilk"), ("word", "🌧🌲", "Rainforest"),
]
EMOJI_HARD = {"Back to the Future", "Inside Out", "Cast Away", "Interstellar", "The Matrix", "Forrest Gump", "Narnia",
              "How to Train Your Dragon", "School of Rock", "Charlotte's Web", "Cinderella", "Sri Lanka",
              "Iceland", "Peru", "Russia", "Indonesia", "Turkey", "Finland", "Honeymoon", "Cowboy", "Seahorse",
              "Eggplant", "Earring", "Buttermilk", "Rainforest"}
# instantly solved at a glance: never the opening round (the opener must make people think for a second)
EMOJI_EASY = {"Frozen", "Jaws", "Spider-Man", "Batman", "Cars", "Finding Nemo", "The Lion King", "Titanic", "Toy Story",
              "Italy", "France", "Japan", "Mexico", "Australia", "Canada", "USA", "Sunflower", "Starfish", "Snowman",
              "Football", "Catfish", "Brazil", "New Zealand", "Sunglasses", "Rainbow", "Butterfly", "Pancake", "Doghouse", "Handbag"}
# picture for each this-or-that option (one codepoint each; options without one get a text-only tile)
TOT_EMOJI = {"A cheetah": "🐆", "A day": "🌅", "A diving falcon": "🦅", "A newborn baby": "👶", "A year": "📅",
             "Africa": "🌍", "Air": "💨", "Alaska": "🐻", "All ants": "🐜", "All wild birds and mammals": "🦁",
             "An adult": "🧑", "An ostrich's brain": "🧠", "An ostrich's eye": "👁", "Australia": "🦘",
             "Betty White": "👵", "Calculus": "🧮", "Central Park": "🏞", "Earth's diameter": "🌎", "Europe": "🏰",
             "Ford": "🚗", "France": "🥖", "Greenland": "🧊", "Harvard University": "🎓", "Lightning": "⚡",
             "Mauna Kea": "🌋", "Monaco": "🎰", "Mount Everest": "🏔", "Nintendo": "🎮", "Oxford University": "📚",
             "Russia": "🪆", "Saturn": "🪐", "Sharks": "🦈", "Sliced bread": "🍞", "Stars in the Milky Way": "🌌",
             "Stegosaurus": "🦕", "Texas": "🤠", "The Great Pyramid": "🔺", "The Great Wall of China": "🧱",
             "The Moon": "🌙", "The Sun's surface": "☀", "The fax machine": "📠", "The last woolly mammoth": "🦣",
             "The telephone": "☎", "Trees": "🌲", "Trees on Earth": "🌳", "Vatican City": "⛪", "Water": "💧", "You": "🙋"}
# listfill: picture of the thing being asked about (baby animals: the parent animal)
LISTFILL_EMOJI = {"dog": "🐕", "cat": "🐈", "cow": "🐄", "sheep": "🐑", "horse": "🐎", "duck": "🦆", "pig": "🐖",
                  "frog": "🐸", "bear": "🐻", "goat": "🐐", "kangaroo": "🦘", "swan": "🦢", "owl": "🦉", "deer": "🦌",
                  "goose": "🪿", "seal": "🦭", "eagle": "🦅", "pigeon": "🕊", "hare": "🐇", "turkey": "🦃",
                  "oyster": "🦪", "hawk": "🦅"}

# (question, option A, option B, correct "a"/"b", spoken explanation). Sources: standard references
# (Britannica / Wikipedia / NASA); figures rounded conservatively. Checked 2026-12-17, audited 2026-12-18 (docs/quiz-audit.md).
THIS_OR_THAT = [
    ("Which is older?", "Oxford University", "The Aztec Empire", "a",
     "Oxford was teaching by 1096. The Aztec capital was founded in 1325."),
    ("Which is older?", "Harvard University", "Calculus", "a",
     "Harvard was founded in 1636. Newton and Leibniz worked out calculus decades later."),
    ("Which is older?", "Sharks", "Trees", "a",
     "Sharks go back about 450 million years. The first trees appeared about 385 million years ago."),
    ("Which came first?", "The fax machine", "The telephone", "a",
     "Alexander Bain patented a fax machine in 1843. The telephone came in 1876."),
    ("Which came first?", "The lighter", "The match", "a",
     "Döbereiner's lighter came in 1823. Friction matches came in 1826."),
    ("Which is older?", "The Great Pyramid", "The last woolly mammoth", "a",
     "The pyramid was built around 2560 BC. The last mammoths lived until about 2000 BC."),
    ("Who lived closer in time to Cleopatra?", "The pyramid builders", "You", "b",
     "Cleopatra died in 30 BC, about 2,500 years after the Great Pyramid was built."),
    ("Who lived closer in time to T. rex?", "Stegosaurus", "You", "b",
     "T. rex lived about 66 million years ago. Stegosaurus lived about 150 million years ago."),
    ("Which is older?", "Betty White", "Sliced bread", "a",
     "Betty White was born in 1922. Sliced bread was first sold in 1928."),
    ("Which is older?", "Nintendo", "Ford", "a",
     "Nintendo started in 1889 as a playing card company. Ford was founded in 1903."),
    ("Which is wider?", "Australia", "The Moon", "a",
     "Australia is about 4,000 kilometers wide. The Moon is about 3,475 kilometers across."),
    ("Which has more surface area?", "Russia", "Pluto", "a",
     "Russia covers about 17.1 million square kilometers. All of Pluto is about 16.7 million."),
    ("Which is bigger?", "Greenland", "Africa", "b",
     "Africa is about 14 times bigger. Most maps just stretch Greenland."),
    ("Which is bigger?", "Alaska", "Texas", "a",
     "Alaska is about two and a half times the size of Texas."),
    ("Which is taller from base to peak?", "Mount Everest", "Mauna Kea", "b",
     "Mauna Kea is over 10,000 meters from its base on the sea floor. Everest is 8,849 meters."),
    ("Which is bigger?", "Vatican City", "Central Park", "b",
     "Central Park is about 3.4 square kilometers. Vatican City is under half a square kilometer."),
    ("Which is bigger?", "Monaco", "Central Park", "b",
     "Monaco is about 2 square kilometers. Central Park is about 3.4."),
    ("Which is bigger?", "An ostrich's eye", "An ostrich's brain", "a",
     "An ostrich's eye is bigger than its brain."),
    ("Which has more bones?", "A newborn baby", "An adult", "a",
     "Babies have around 270 to 300 bones. Many fuse, so adults have 206."),
    ("Which is there more of?", "Trees on Earth", "Stars in the Milky Way", "a",
     "Earth has about 3 trillion trees. The Milky Way has about 100 to 400 billion stars."),
    ("Which is hotter?", "Lightning", "The Sun's surface", "a",
     "Lightning can reach about 30,000 kelvin, around five times hotter than the Sun's surface."),
    ("Which is faster at top speed?", "A cheetah", "A diving falcon", "b",
     "A diving peregrine falcon passes 300 kilometers per hour. A cheetah tops out around 110."),
    ("Which has more countries?", "Africa", "Europe", "a",
     "Africa has 54 countries. Europe has about 44."),
    ("Which planet is hotter?", "Mercury", "Venus", "b",
     "Venus averages about 465 degrees Celsius. Its thick air traps the heat, even though Mercury is closer to the Sun."),
    ("Where does sound travel faster?", "Water", "Air", "a",
     "Sound moves about four times faster in water than in air."),
    ("Which has more time zones?", "France", "Russia", "a",
     "France has 12 time zones, counting its overseas territories. Russia has 11."),
    ("Which has more known moons?", "Saturn", "Jupiter", "a",
     "Saturn has over 270 known moons, more than any other planet. Jupiter has fewer."),
    ("Which is longer?", "The Great Wall of China", "Earth's diameter", "a",
     "All the wall's sections add up to about 21,000 kilometers. Earth is about 12,700 kilometers across."),
    ("Which weighs more in total?", "All ants", "All wild birds and mammals", "a",
     "A 2022 study estimated all ants outweigh all wild birds and wild mammals combined."),
    ("On Venus, which is longer?", "A day", "A year", "a",
     "Venus takes about 243 Earth days to spin once, but only 225 to orbit the Sun."),
]


# "listfill" format: one screen, 10 numbered slots filled one by one (easy -> hard).
# {thing: (question template, spoken template, [(prompt, answer, difficulty)])}. Answers short (<= 18 chars).
# Only textbook answers: one clear, standard answer per prompt (no either/or capitals, no fuzzy opposites).
LISTFILL = {
    "opposites": ("Opposite of {p}?", "The opposite of {p}?", [
        ("hot", "Cold", "easy"), ("up", "Down", "easy"), ("happy", "Sad", "easy"), ("fast", "Slow", "easy"),
        ("full", "Empty", "easy"), ("wet", "Dry", "easy"), ("push", "Pull", "easy"), ("win", "Lose", "easy"),
        ("day", "Night", "easy"), ("early", "Late", "easy"), ("first", "Last", "easy"), ("asleep", "Awake", "easy"),
        ("maximum", "Minimum", "medium"), ("ascend", "Descend", "medium"), ("include", "Exclude", "medium"),
        ("import", "Export", "medium"), ("increase", "Decrease", "medium"), ("interior", "Exterior", "medium"),
        ("optimist", "Pessimist", "medium"), ("synonym", "Antonym", "medium"), ("visible", "Invisible", "medium"),
        ("majority", "Minority", "medium"), ("horizontal", "Vertical", "medium"), ("introvert", "Extrovert", "medium"),
        ("transparent", "Opaque", "hard"), ("benevolent", "Malevolent", "hard"), ("zenith", "Nadir", "hard"),
        ("convex", "Concave", "hard"), ("acquit", "Convict", "hard"), ("sympathy", "Antipathy", "hard"),
        ("verbose", "Concise", "hard"), ("frugal", "Extravagant", "hard"), ("novice", "Expert", "hard"),
    ]),
    "capitals": ("Capital of {p}?", "The capital of {p}?", [
        ("France", "Paris", "easy"), ("Japan", "Tokyo", "easy"), ("Italy", "Rome", "easy"), ("Spain", "Madrid", "easy"),
        ("Germany", "Berlin", "easy"), ("the UK", "London", "easy"), ("Russia", "Moscow", "easy"), ("Egypt", "Cairo", "easy"),
        ("Greece", "Athens", "easy"), ("China", "Beijing", "easy"),
        ("Canada", "Ottawa", "medium"), ("Australia", "Canberra", "medium"), ("Brazil", "Brasília", "medium"),
        ("Turkey", "Ankara", "medium"), ("Argentina", "Buenos Aires", "medium"), ("Sweden", "Stockholm", "medium"),
        ("Norway", "Oslo", "medium"), ("Portugal", "Lisbon", "medium"), ("Ireland", "Dublin", "medium"),
        ("South Korea", "Seoul", "medium"), ("Thailand", "Bangkok", "medium"), ("Kenya", "Nairobi", "medium"),
        ("Peru", "Lima", "medium"), ("Finland", "Helsinki", "medium"),
        ("New Zealand", "Wellington", "hard"), ("Switzerland", "Bern", "hard"), ("Morocco", "Rabat", "hard"),
        ("Vietnam", "Hanoi", "hard"), ("Nigeria", "Abuja", "hard"), ("Pakistan", "Islamabad", "hard"),
        ("Mongolia", "Ulaanbaatar", "hard"), ("Iceland", "Reykjavík", "hard"), ("Ecuador", "Quito", "hard"),
        ("Myanmar", "Naypyidaw", "hard"),
    ]),
    "baby animals": ("Baby {p}?", "What is a baby {p} called?", [
        ("dog", "Puppy", "easy"), ("cat", "Kitten", "easy"), ("cow", "Calf", "easy"), ("sheep", "Lamb", "easy"),
        ("horse", "Foal", "easy"), ("duck", "Duckling", "easy"), ("pig", "Piglet", "easy"), ("frog", "Tadpole", "easy"),
        ("bear", "Cub", "easy"), ("goat", "Kid", "easy"),
        ("kangaroo", "Joey", "medium"), ("swan", "Cygnet", "medium"), ("owl", "Owlet", "medium"), ("deer", "Fawn", "medium"),
        ("goose", "Gosling", "medium"), ("seal", "Pup", "medium"), ("eagle", "Eaglet", "medium"),
        ("eel", "Elver", "hard"), ("pigeon", "Squab", "hard"), ("hare", "Leveret", "hard"), ("turkey", "Poult", "hard"),
        ("platypus", "Puggle", "hard"), ("oyster", "Spat", "hard"), ("hawk", "Eyas", "hard"),
    ]),
    # Bible quiz on paper: 2.0M on 5k subs (2026-12-19), quiz niche #1 two days running. Textbook answers only.
    "bible answers": ("{p}", "{p}", [
        ("Who built the ark?", "Noah", "easy"), ("Who was the first man?", "Adam", "easy"),
        ("Who killed Goliath?", "David", "easy"), ("Who was swallowed by a big fish?", "Jonah", "easy"),
        ("Who led Israel out of Egypt?", "Moses", "easy"), ("Who was thrown to the lions?", "Daniel", "easy"),
        ("Where was Jesus born?", "Bethlehem", "easy"), ("Who betrayed Jesus?", "Judas", "easy"),
        ("First book of the Bible?", "Genesis", "easy"), ("Whose strength was in his hair?", "Samson", "easy"),
        ("Who denied Jesus three times?", "Peter", "easy"), ("The first garden?", "Eden", "easy"),
        ("Who was Abraham's wife?", "Sarah", "medium"), ("Who was sold by his brothers?", "Joseph", "medium"),
        ("The wisest king?", "Solomon", "medium"), ("Last book of the Bible?", "Revelation", "medium"),
        ("Who killed Abel?", "Cain", "medium"), ("Who baptized Jesus?", "John the Baptist", "medium"),
        ("Who was Moses' brother?", "Aaron", "medium"), ("Whose walls fell to trumpets?", "Jericho", "medium"),
        ("Oldest man in the Bible?", "Methuselah", "hard"), ("Who sold his birthright for stew?", "Esau", "hard"),
        ("Who was Ruth's mother-in-law?", "Naomi", "hard"), ("Which queen saved her people in Persia?", "Esther", "hard"),
        ("First king of Israel?", "Saul", "hard"), ("Jacob's favorite wife?", "Rachel", "hard"),
        ("Who went up in a chariot of fire?", "Elijah", "hard"), ("Who climbed a tree to see Jesus?", "Zacchaeus", "hard"),
        ("Who was Moses' sister?", "Miriam", "hard"), ("Which book comes after Acts?", "Romans", "hard"),
    ]),
}


# "clues" format: guess the country from 3 clues, vague first, the giveaway last (untested idea, research/report-2026-12-22.md).
# Checked 2026-12-23: borders, currencies, capitals, languages and area against the world-countries 5.1.0 dataset (npm);
# landmarks against UNESCO, encyclopedia and government pages. Names must be in assets/flags/names.json (the reveal shows the flag).
CLUES = [  # (country, difficulty, clue 1 vague -> clue 3 giveaway)
    ("Egypt", "easy", "It borders Libya and Sudan", "The Suez Canal runs through it", "The pyramids of Giza are here"),
    ("Japan", "easy", "It has no land borders", "Its currency is the yen", "Its highest peak is Mount Fuji"),
    ("Brazil", "easy", "It borders ten countries or territories", "People here speak Portuguese", "Rio de Janeiro is one of its cities"),
    ("Australia", "easy", "It has no land borders", "Its capital is Canberra", "The Great Barrier Reef is here"),
    ("Italy", "easy", "It borders Austria and Slovenia", "It surrounds two tiny countries", "It is shaped like a boot"),
    ("Canada", "easy", "It has the world's longest coastline", "English and French are official", "A maple leaf is on its flag"),
    ("India", "easy", "It borders Nepal and Bangladesh", "Its currency is the rupee", "The Taj Mahal is here"),
    ("Mexico", "easy", "It borders Guatemala and Belize", "Its currency is the peso", "Chichen Itza is here"),
    ("Switzerland", "medium", "Landlocked, with five neighbors", "It has four national languages", "Its flag is a square"),
    ("Turkey", "medium", "It borders Greece and Bulgaria", "Its capital is Ankara", "Istanbul is its largest city"),
    ("Peru", "medium", "It borders Ecuador and Bolivia", "Its currency is the sol", "Machu Picchu is here"),
    ("Norway", "medium", "It borders Finland and Russia", "Its currency is the krone", "It is famous for its fjords"),
    ("Kenya", "medium", "It borders Ethiopia and Uganda", "The equator runs through it", "Its capital is Nairobi"),
    ("Thailand", "medium", "It borders Laos and Cambodia", "Its currency is the baht", "Its capital is Bangkok"),
    ("Argentina", "medium", "It borders Chile and Uruguay", "Its currency is the peso", "Its capital is Buenos Aires"),
    ("South Africa", "medium", "It surrounds another country", "It has three capital cities", "Cape Town is one of them"),
    ("Ecuador", "hard", "It borders only two countries", "It uses the US dollar", "The Galapagos Islands belong to it"),
    ("Moldova", "hard", "It borders only two countries", "They are Romania and Ukraine", "Its capital is Chisinau"),
    ("Luxembourg", "hard", "Landlocked, with three neighbors", "They are France, Belgium and Germany", "Its capital has the same name"),
    ("Ghana", "hard", "It borders Togo and Ivory Coast", "English is its official language", "Its capital is Accra"),
    ("Jordan", "hard", "It borders Iraq and Saudi Arabia", "Its currency is the dinar", "The ancient city of Petra is here"),
    ("Senegal", "hard", "It borders Mali and Mauritania", "It almost surrounds The Gambia", "Its capital is Dakar"),
    ("Slovenia", "hard", "It borders Italy and Croatia", "It uses the euro", "Its capital is Ljubljana"),
    ("Ethiopia", "hard", "It borders Kenya and Somalia", "It has no coast", "Its capital is Addis Ababa"),
]


# The country a clues video opens on: clue 1 is on screen from frame 0 and must make people think. Never one it gives away
# (it was "Biggest country in South America") nor the bare "It has no land borders", which fits dozens of countries.
CLUE_OPENERS = ["South Africa", "Egypt", "Italy", "India", "Mexico", "Brazil", "Switzerland"]


# Emoji decoys (arm decoys = close / old). "old" draws them at random from the category, which made these answers obvious
# (Titanic next to Bee Movie). "close" uses three believable ones. Max 20 items; every other item is the same in both arms.
CLOSE_DECOYS = {
    "Jaws": ["Free Willy", "Finding Dory", "Cast Away"],
    "Titanic": ["The Perfect Storm", "Poseidon", "Pearl Harbor"],
    "The Lion King": ["Madagascar", "The Jungle Book", "Tarzan"],
    "Ratatouille": ["Stuart Little", "Flushed Away", "Chef"],
    "Kung Fu Panda": ["The Karate Kid", "Mulan", "Brother Bear"],
    "WALL-E": ["Robots", "Big Hero 6", "The Iron Giant"],
    "Batman": ["Superman", "Spider-Man", "Ant-Man"],
    "Star Wars": ["Star Trek", "Guardians of the Galaxy", "Galaxy Quest"],
    "It": ["Saw", "Halloween", "Child's Play"],
    "King Kong": ["Godzilla", "Tarzan", "Jumanji"],
    "Ghostbusters": ["Casper", "Beetlejuice", "The Haunted Mansion"],
    "Italy": ["Greece", "Spain", "Portugal"],
    "Mexico": ["Spain", "Peru", "Colombia"],
    "Germany": ["Czechia", "Belgium", "Netherlands"],
    "Switzerland": ["Austria", "Belgium", "Germany"],
    "Canada": ["Finland", "Sweden", "Norway"],
    "Sunflower": ["Daisy", "Sunset", "Daylight"],
    "Snowman": ["Snowboard", "Snowball", "Snowflake"],
    "Catfish": ["Goldfish", "Dogfish", "Swordfish"],
    "Raincoat": ["Umbrella", "Overcoat", "Rainstorm"],
}
