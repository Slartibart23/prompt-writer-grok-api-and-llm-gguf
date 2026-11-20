"""Template persons for the library ("📥 Add templates" in the persons dialog).

Fictional characters that differ clearly in origin, skin tone, age, height,
build and hair. Only the outer appearance is described, in words an image model
can show: no numbers for height or age, no clothing (that belongs to the
scene). The label is the real name (Kenji); the name written into the prompt
has one digit for a letter (K3nji) and so works as a trigger. A description
that starts with "A group of" makes the entry a group of named persons (see
forge_node.is_group); the group's label is not written into the prompt."""

from . import library

_PERSONS = {
    "S3an": "S3an is an Irish man in his early twenties with very pale, freckled skin that "
            "reddens easily on his cheeks and nose. He is tall and very slim, with narrow "
            "shoulders, long arms and a boyish face with a pointed chin. His bright copper-red "
            "hair falls in loose, unruly curls to his ears, and his eyes are a clear green under "
            "pale red eyebrows.",
    "R4fael": "R4fael is a Brazilian man in his late twenties with warm olive-brown skin and an "
              "athletic, well-proportioned build of average height. His dark brown hair is cut "
              "short, with tight curls on top and neatly faded sides. He has warm brown eyes, "
              "thick eyebrows, a thin dark moustache and a wide, easy smile.",
    "S1one": "S1one is a Samoan man in his early thirties with warm brown skin and a very tall, "
             "massive build with broad shoulders and a heavy, powerful frame. His long, thick "
             "black hair is tied back in a tight bun on the crown of his head. A dark traditional "
             "Samoan tattoo of dense geometric bands covers his left shoulder and upper arm, and "
             "he has a broad face, dark eyes and a short, neat black beard.",
    "K3nji": "K3nji is a Japanese man in his mid thirties with light skin with a warm undertone "
             "and a slim build of average height. His straight black hair is cut short, with a "
             "sharp side parting and a neat fringe that is slightly longer at the front. He has "
             "narrow dark brown eyes behind thin rectangular black-framed glasses, a smooth, "
             "clean-shaven face and a calm, focused expression.",
    "4rjun": "4rjun is a Punjabi man from India in his early forties with medium brown skin and a "
             "stocky build with a round belly, a little shorter than average. His thick black "
             "hair is wavy and swept back, with the first grey strands above his ears. He has a "
             "full, carefully groomed black moustache, dark expressive eyes under heavy brows and "
             "a broad, friendly face.",
    "Kw4me": "Kw4me is a Ghanaian man in his late forties with very dark, smooth skin; he is very "
             "tall, broad-shouldered and heavily muscular. His head is clean-shaven, and he wears "
             "a short, neatly trimmed black full beard with a few grey hairs on the chin. He has "
             "deep-set dark brown eyes, a wide nose and a strong, square jaw.",
    "K4rim": "K4rim is an Egyptian man in his late fifties with light olive skin and a short, "
             "heavyset build with a thick neck and a broad chest. He is bald on top, and the "
             "close-cropped hair left around his temples and the back of his head is grey. He "
             "has a prominent hooked nose, dark heavy-lidded eyes, deep lines around his mouth "
             "and dense grey stubble.",
    "0lav": "0lav is a Norwegian man in his late sixties with pale, weathered skin and a very "
            "tall, gaunt frame with long limbs and bony shoulders. His long silver-blond hair is "
            "pulled back into a loose ponytail, and a full grey beard reaches down to his chest. "
            "He has deep-set pale blue eyes, a long straight nose and deep wrinkles across his "
            "forehead and around his eyes.",
    "4mara": "4mara is a Nigerian woman in her mid twenties with smooth dark brown skin and a "
             "tall, slender build with long legs and a long, graceful neck. Her black hair is "
             "styled in long, thin box braids that fall to the middle of her back. She has high "
             "cheekbones, large dark brown eyes with long lashes, full lips and a wide, bright "
             "smile.",
    "J1woo": "J1woo is a Korean woman in her early fifties with light, fair skin and a petite, "
             "slight build, clearly shorter than most people around her. Her straight black hair "
             "is cut in a sharp chin-length bob streaked with silver-grey strands. She has a "
             "round face, dark brown eyes, fine laugh lines and neatly shaped eyebrows.",
}

_GROUPS = {
    "Group of men I":
        "A group of six men, each clearly different from the others. B0ris is a Russian man in "
        "his fifties with pale skin and a very tall, barrel-chested build; his grey hair is cut "
        "in a short buzz cut, and his nose is flattened from an old break. M4teo is an Argentine "
        "man in his late twenties of average height and a wiry build, with light tan skin, "
        "slicked-back black hair and a dark three-day stubble. 0usmane is a Senegalese man in his "
        "thirties with very dark skin and a very tall, lanky frame; he wears his black hair in "
        "short twists and has a narrow, angular face. T4koda is a Lakota man in his forties with "
        "copper-brown skin and a broad, solid build; his long, straight black hair falls loose "
        "over his shoulders. M1nh is a Vietnamese man in his early twenties, short and "
        "sinewy, with light golden skin and spiky hair dyed platinum blond. J4n is a Dutch man in "
        "his sixties, tall and heavy, with ruddy skin, a bald head and thick white mutton-chop "
        "sideburns.",
    "Group of men II":
        "A group of six extremely fat German men between their mid twenties and mid thirties, "
        "each clearly different from the others and all well-groomed. T0bias is in his late "
        "twenties, of average height and enormously obese, with a huge round belly, full rosy "
        "cheeks and fair skin; his light brown hair is cut short and neatly styled with a side "
        "parting, and he is clean-shaven. Fl0rian is in his early thirties, very tall and "
        "massively heavy, with broad shoulders, a big belly, a thick neck, light skin, short "
        "dark-blond hair with a neat fade and a carefully trimmed full beard. S3bastian is in his "
        "mid thirties, short and very wide, with a round face, a soft double chin, pale freckled "
        "skin and copper-red hair in a tidy crew cut. D3nnis is in his late twenties, tall and "
        "extremely fat, with a heavy chest and a wide belly, lightly tanned skin, neatly "
        "combed-back dark brown hair and well-kept short stubble. M4rco is in his early thirties, "
        "of average height and enormously round, with light olive skin, black wavy hair cut short "
        "at the sides and a neatly shaped goatee. K3vin is in his mid twenties, tall and immensely "
        "heavy, with very fair skin, a broad, friendly face, small dark-rimmed glasses and a blond "
        "undercut with the top combed to one side.",
    "Group of men III":
        "A group of six Nigerian men, each clearly different from the others, from extremely fat "
        "to very thin. 3meka is in his forties, of average height and enormously obese, with very "
        "dark, smooth skin, a huge round belly, a heavy double chin and a gleaming shaved head. "
        "Ch1nedu is in his fifties, tall and heavy, with deep brown skin, a broad, thick-set body "
        "with a solid belly, close-cropped greying hair and a short grey beard. 4debayo is in his "
        "thirties, short and stocky, with dark brown skin, broad shoulders, a round face and a "
        "short black afro with a sharp hairline. 0binna is in his late twenties, of average "
        "height, with very dark skin, a lean, muscular body and short dreadlocks tied up on top "
        "of his head. F3mi is in his early twenties, tall and slim, with warm medium-brown skin, a "
        "narrow face, a high-top fade and a thin moustache. 1kenna is in his sixties, very tall "
        "and very thin, with dark, weathered skin, bony shoulders, long thin arms, hollow cheeks, "
        "short white hair and a neat white goatee.",
    "Group of men IV":
        "A group of six very fat men from different cultures, each clearly different from the "
        "others and each with a big belly. M3hmet is a Turkish man in his fifties of average "
        "height, with light olive skin, a big, hard, round belly, a thick black moustache and "
        "short black hair greying at the temples. R0drigo is a Mexican man in his forties, short "
        "and wide, with warm tan skin, a soft belly that hangs low, a round face, slicked-back "
        "black hair and a thin goatee. D4le is an American man from Texas in his sixties, very "
        "tall and heavy, with ruddy, sun-reddened skin, a huge beer belly, a thick neck, thin "
        "white hair and a bushy white horseshoe moustache. W3i is a Chinese man in his thirties, "
        "short and round, with light skin, a full, round face, small round glasses, a big round "
        "belly and straight black hair cut in a bowl shape. V1liami is a Tongan man in his late "
        "twenties, very tall and massive, with warm brown skin, a huge belly, broad, heavy "
        "shoulders, thick curly black hair and a full black beard. K0stas is a Greek man in his "
        "seventies of average height, with tanned, deeply lined skin, a belly round as a drum, "
        "thick grey chest hair, bushy grey eyebrows and a bald head ringed by white curls.",
    "Group of men V":
        "A group of six young German men in their early twenties, each clearly different from "
        "the others and ordinary in appearance. Luk4s is tall and slim, with fair skin, light "
        "freckles and short dark-blond hair in an undercut, combed to one side. J0nas is of "
        "average height with a sporty, compact build, light skin, short brown hair with a messy "
        "fringe and light stubble. F1nn is very tall and lanky, with pale skin, a long, narrow "
        "face, a reddish-blond buzz cut and a thin, patchy beard. L3on is shorter than the others "
        "and slightly chubby, with a round, friendly face, light skin with rosy cheeks and wavy "
        "chestnut-brown hair to his ears. P4ul is of average height and broad-shouldered, with "
        "light olive skin, dark brown eyes, short black curls and a neatly trimmed short beard. "
        "N1klas is tall with a slim, slightly gangly build, light skin, chin-length straight "
        "blond hair tucked behind his ears and thin round glasses.",
    "Group of women I":
        "A group of four women, each clearly different from the others. S0fia is an Italian woman "
        "in her late thirties of average height with a curvy figure and olive skin; her long, "
        "dark brown hair falls in loose waves past her shoulders. Fre1ja is a Swedish woman in her "
        "early twenties, very tall and athletic, with fair skin, ice-blue eyes and a long "
        "platinum-blonde braid. L3ila is an Iranian woman in her forties, petite and slender, with "
        "light olive skin, thick dark eyebrows and dense black hair gathered in a low bun. Gr4ce "
        "is a Jamaican woman in her sixties, short and plump, with deep brown skin, a warm round "
        "face and short natural grey hair.",
}

# prompt name -> (label = real name, gender). The prompt name swaps the first a, e, i
# or o of the real name for 4, 3, 1 or 0 (see web/grok_prompt_forge.js triggerName).
_LABELS = {
    "S3an": ("Sean", "m"), "R4fael": ("Rafael", "m"), "S1one": ("Sione", "m"),
    "K3nji": ("Kenji", "m"), "4rjun": ("Arjun", "m"), "Kw4me": ("Kwame", "m"),
    "K4rim": ("Karim", "m"), "0lav": ("Olav", "m"), "4mara": ("Amara", "f"),
    "J1woo": ("Jiwoo", "f"),
}
_GROUP_GENDERS = {"Group of men I": "m", "Group of men II": "m", "Group of men III": "m",
                  "Group of men IV": "m", "Group of men V": "m", "Group of women I": "f"}

# Group labels up to 1.7.x -> since 1.8.0. add_to_library renames them in your library
# (your own edits stay); a workflow that still selects an old label finds the new one
# (forge_node.selected_persons).
RENAMED = {"Group_of_men": "Group of men I", "Group_of_women": "Group of women I"}
# Group texts of earlier builds, by current label: a group that still holds one of
# them unchanged gets the current template text from add_to_library.
_OUTDATED_GROUPS = {
    "Group of men I": (_GROUPS["Group of men I"].replace(  # up to 1.7.x as Group_of_men
        "falls loose over his shoulders", "is worn in two braids over his shoulders"),),
    "Group of men II": (  # 1.8.0
        "A group of six extremely fat German men, each clearly different from the others and all "
        "unkempt. H0rst is in his fifties, of average height and enormously obese, with a huge "
        "round belly that hangs down over his thighs, a thick double chin and flushed, blotchy "
        "skin; his greasy brown hair is combed over a bald crown, and patchy grey stubble covers "
        "his jowls. D1eter is in his sixties, short and immensely wide, with pale, pasty skin, deep "
        "rolls of fat on his neck and back, a shiny bald head with a greasy grey fringe and a "
        "yellowed, untrimmed walrus moustache. Kl4us is in his forties, very tall and massively "
        "obese, with ruddy, sweaty skin, a heavy belly and a broad, sagging chest; his long, "
        "thinning dirty-blond hair hangs in a lank mullet, and a scraggly beard grows in uneven "
        "patches. W3rner is in his seventies, short and round as a barrel, with sallow, wrinkled "
        "skin, a vast belly, tufts of white hair sticking out above his ears and wild, bushy "
        "eyebrows. B3rnd is in his thirties, of average height and extremely fat, with a soft, "
        "puffy face, pale skin with red cheeks, a bulging belly, a shaggy, unwashed brown beard "
        "and a tangled mop of dark hair. R4iner is in his late fifties, tall and enormously heavy, "
        "with a sunburnt, leathery face, a hanging belly, thick arms, an unevenly grown-out grey "
        "buzz cut and nicotine-yellowed teeth and fingers.",),
}

# Style blocks: short and concrete, only visible features, and only positive words.
# A style says what the picture is and how it was made (painted, drawn, computer-
# generated ...) - never what it is not: image models are pulled towards every word
# in a prompt, negated or not, so "not realistic" would bring realism back. The
# light is set separately on the writer node (light: free / daylight / night / redlight /
# rundown / threatening).
_STYLES = {
    "Natural daylight":
        "Natural photograph in clear, white, neutral daylight. The light falls evenly from "
        "the sky or a window and leaves soft shadows. The colours are true to life, calm and "
        "lightly saturated, just as the eye sees them.",
    "Cartoon":
        "Hand-drawn 2D cartoon illustration, drawn and coloured by hand like a classic "
        "animated cartoon. Every form is outlined in bold, clean black ink and filled with "
        "flat, bright colour. Simple two-tone cel shading, rounded and slightly exaggerated "
        "shapes, and big expressive cartoon faces with large eyes.",
    "Oil painting":
        "Traditional oil painting on stretched canvas, painted by hand with bristle brushes "
        "and a palette knife. Every surface is built from visible, directional brushstrokes, "
        "thick impasto ridges in the highlights and thin translucent glazes in the shadows. "
        "The canvas weave shows through the paint, and the varnish gives the whole painting a"
        " soft sheen.",
    "Line drawing":
        "Minimalist black ink line art, drawn by hand with a fine pen on bright white paper. "
        "Every person and object exists only as a crisp outline of even line weight. Large "
        "areas of empty white paper and clean graphic contours, in the look of a hand-inked "
        "illustration.",
    "Watercolour":
        "Watercolour painting, painted by hand on cold-pressed white paper. Every shape is "
        "made of soft, transparent washes that bleed into each other, with wet-in-wet blooms,"
        " granulating pigment and hard dried edges. Large areas of glowing white paper and "
        "visible paper texture throughout.",
    "Pencil sketch":
        "Rough graphite pencil sketch, drawn by hand in a sketchbook on off-white paper. "
        "Every form is built from visible pencil strokes: loose construction lines, hatching "
        "and cross-hatching in the shadows, smudged soft graphite tones and eraser marks. "
        "Unfinished, fading edges and grey graphite on paper throughout, with the paper grain"
        " visible.",
    "Anime":
        "Japanese anime illustration in the look of a modern anime film, drawn and coloured "
        "digitally. Clean, thin line art, large glossy expressive eyes, simplified noses and "
        "mouths, smooth cel shading with crisp, flat shadow shapes, and a bright, saturated "
        "colour palette with painted anime backgrounds.",
    "Manga":
        "Full-colour Japanese manga illustration in the look of a manga colour page or "
        "volume cover, inked by hand and coloured with alcohol markers. Bold brush-pen "
        "outlines, large expressive manga eyes, screentone dot textures, dynamic speed lines "
        "and crisp hatching, filled with vivid colours and layered marker shading.",
    "Hentai":
        "Explicit Japanese hentai illustration, drawn and coloured digitally in the style of "
        "adult anime. Adult characters with mature faces and fully grown adult body "
        "proportions, glossy anime eyes, smooth cel shading with soft gradients, flushed skin"
        " with shiny highlights, detailed anatomy and bold, clean line art.",
    "Comic book":
        "Western comic book panel, inked and coloured by hand. Heavy black ink outlines and "
        "feathered hatching, halftone dot shading, bold flat saturated colours and a dynamic,"
        " action-packed composition, like a printed superhero comic.",
    "3D render":
        "Stylised 3D CGI render, a computer-generated image in the look of a modern animated "
        "feature film. Every person and object is a smooth, rounded 3D model with soft "
        "subsurface materials, simplified clean surfaces and gentle studio-like rendering.",
    "Vintage film photo":
        "Photograph shot on 35mm colour film in the 1970s. Fine film grain, slightly faded "
        "warm colours and soft contrast. Natural, unposed framing.",
    "Van Gogh":
        "Post-impressionist oil painting by Vincent van Gogh, painted by hand in thick "
        "impasto like The Starry Night and his self-portraits. Every surface - faces, "
        "clothes, ground and sky - is built from short, bold, swirling brushstrokes that "
        "follow the forms. Vivid complementary colours such as cobalt blue, chrome yellow and"
        " emerald green, with raised ridges of paint across the whole canvas.",
    "Rembrandt":
        "Dutch Golden Age oil painting by Rembrandt van Rijn, painted by hand in the manner "
        "of the seventeenth century. Strong chiaroscuro: one warm beam of light carves the "
        "faces and hands out of a deep umber darkness. Warm earthy browns, ochres and golds, "
        "layered glazes, visible brushwork in the highlights and an aged amber varnish with "
        "fine craquelure.",
    "Simpsons":
        "2D cartoon in the style of The Simpsons TV series, drawn and coloured as classic "
        "hand-made cel animation. Every character has bright yellow skin, large round bulging"
        " eyes with small black pupils, an overbite, four-fingered hands and thick black "
        "outlines, in flat, saturated Springfield colours.",
    "Pixar":
        "Computer-animated 3D image in the style of a Pixar feature film, a CGI render. Every"
        " character is a stylised 3D model with large expressive eyes, soft rounded "
        "proportions and smooth subsurface-scattered skin, in a bright, cheerful, carefully "
        "lit animated-movie world.",
    "GTA VI":
        "Digital illustration in the style of a Grand Theft Auto loading screen and the GTA "
        "VI cover art, painted digitally. Bold stylised figures with crisp graphic outlines "
        "and cel-shaded, posterised colour areas, smooth painterly gradients, saturated Miami"
        " colours of teal, magenta and orange, and a striking poster composition.",
}


# In the format of an exported library (library.import_entries): label -> entry.
# A single person's name is also their trigger.
TEMPLATES = {
    "persons": {
        **{_LABELS[name][0]: {"name": name, "gender": _LABELS[name][1], "trigger": name,
                              "description": text, "voice": ""} for name, text in _PERSONS.items()},
        **{label: {"name": "", "gender": _GROUP_GENDERS[label], "trigger": "",
                   "description": text, "voice": ""} for label, text in _GROUPS.items()},
    },
    "styles": {label: {"text": text} for label, text in _STYLES.items()},
}

# Style texts of earlier builds. A style block that still holds one of them
# unchanged is updated by add_to_library; your own edits are never touched.
_OUTDATED_STYLES = {
    "Japanese manga page, drawn by hand in black ink on white paper. Bold brush-pen "
    "lines, large expressive manga eyes, dense solid blacks, screentone dot shading, "
    "dramatic speed lines and crisp hatching, framed as a single manga panel in pure "
    "black and white.",
    "2D cartoon in the style of The Simpsons TV series, drawn and coloured as hand-made "
    "animation. Bright yellow skin, large round eyes with small black pupils, overbites, "
    "four-fingered hands, thick black outlines and flat, saturated colours.",
    "Clean black ink line drawing on plain white paper, clearly not a photograph. "
    "Contours only, drawn with confident lines of even weight. No shading, no colour and "
    "no background texture.",
    "Clean black ink line drawing on plain white paper. Contours drawn with confident "
    "lines of even weight. Pure black lines on a bright white page.",
    "Computer-animated 3D image in the style of a Pixar feature film, a CGI render. Large"
    " expressive eyes, soft rounded stylised proportions, smooth glowing skin shading, "
    "simplified detailed textures and bright, cheerful colours.",
    "Digital illustration in the style of the Grand Theft Auto VI cover art and loading "
    "screens, painted digitally. Bold stylised figures with crisp outlines, smooth "
    "painterly shading, saturated Miami colours of teal, magenta and orange, and a "
    "poster-like composition.",
    "Graphite pencil sketch on off-white sketchbook paper, clearly not a photograph. "
    "Loose construction lines, hatched and cross-hatched shading, and smudged soft tones."
    " Monochrome grey only.",
    "Graphite pencil sketch on off-white sketchbook paper, drawn by hand. Loose "
    "construction lines, hatched and cross-hatched shading and smudged soft tones, all in"
    " shades of grey.",
    "Hand-drawn 2D cartoon illustration, clearly not a photograph. Bold black outlines, "
    "flat bright colours and simple cel shading. Slightly exaggerated, rounded shapes and"
    " expressive faces. No photorealistic skin, textures or lighting.",
    "Hand-drawn 2D cartoon illustration. Bold black outlines, flat bright colours and "
    "simple cel shading. Rounded, slightly exaggerated shapes and big expressive faces, "
    "drawn and coloured by hand.",
    "Japanese anime illustration, clearly not a photograph. Clean line art, large "
    "expressive eyes, smooth cel shading with crisp shadow shapes and a bright, clean "
    "colour palette. No photorealistic textures.",
    "Japanese anime illustration, drawn and coloured digitally. Clean line art, large "
    "expressive eyes, smooth cel shading with crisp shadow shapes and a bright, clean "
    "colour palette.",
    "Oil painting in the style of Rembrandt van Rijn, painted by hand in the manner of "
    "the Dutch Golden Age. Warm earthy browns, ochres and golds, a deep dark background "
    "and one soft beam of light that models the faces, with rich glazes and visible "
    "brushwork.",
    "Oil painting in the style of Vincent van Gogh, painted by hand in thick impasto. "
    "Bold, swirling brushstrokes that follow every form, vivid complementary colours such"
    " as cobalt blue and chrome yellow, and raised ridges of paint across the whole "
    "canvas.",
    "Photorealistic photograph with an entirely natural look. Clear, white, neutral "
    "daylight lights the scene evenly. Shadows are soft and realistic, colours are true "
    "to life and unsaturated. No dramatic lighting, no golden hour, no colour grading, no"
    " vignette and no artificial effects.",
    "Stylised 3D CGI render, a computer-generated image and clearly not a photograph. "
    "Smooth rounded shapes, soft subsurface materials and clean studio-like surfaces, "
    "like a modern animated feature film.",
    "Stylised 3D CGI render, a computer-generated image in the look of a modern animated "
    "feature film. Smooth rounded shapes, soft subsurface materials and clean, simplified"
    " surfaces.",
    "Traditional oil painting on canvas, clearly not a photograph. Visible brushstrokes "
    "and thick impasto in the highlights. Rich but natural colours, softly blended on the"
    " canvas. The fine weave of the canvas shows through in the thin, dark areas.",
    "Traditional oil painting on canvas, painted by hand with brushes. Visible "
    "brushstrokes and thick impasto in the highlights. Rich colours blended softly on the"
    " canvas, with the fine weave of the canvas showing in the thin, dark areas.",
    "Watercolour painting on textured white paper, clearly not a photograph. Soft, "
    "transparent washes of colour that bleed into each other at the edges. Visible paper "
    "grain and areas of untouched white paper.",
    "Watercolour painting on textured white paper, painted by hand. Soft, transparent "
    "washes of colour that bleed into each other at the edges. Visible paper grain and "
    "open areas of bright white paper.",
    "Western comic book panel, clearly not a photograph. Strong black ink lines, halftone"
    " dot shading and bold, saturated flat colours. Dynamic composition with clear "
    "shapes.",
    "Western comic book panel, inked and coloured by hand. Strong black ink lines, "
    "halftone dot shading and bold, saturated flat colours in a dynamic composition.",
}



def add_to_library():
    """Add the templates to your library: new labels are added, groups with an old
    label are renamed, groups and style blocks that still hold an outdated template
    text unchanged are updated, everything else is left alone.
    Returns (added, updated, kept)."""
    data = library.load()
    styles, persons = data["styles"], data["persons"]
    updated = 0
    for old, new in RENAMED.items():
        entry = persons.get(old)
        if entry is None or new in persons:
            continue
        if entry["description"] in _OUTDATED_GROUPS.get(new, ()):
            entry = dict(entry, description=_GROUPS[new])
        library.save("person", new, entry, old_name=old)
        updated += 1
    for label, texts in _OUTDATED_GROUPS.items():
        entry = persons.get(label)
        if entry and entry["description"] in texts:
            library.save("person", label, dict(entry, description=_GROUPS[label]))
            updated += 1
    for label, entry in TEMPLATES["styles"].items():
        current = styles.get(label)
        if current and current["text"] in _OUTDATED_STYLES and current["text"] != entry["text"]:
            library.save("style", label, entry)
            updated += 1
    added, _, skipped = library.import_entries(TEMPLATES, False)
    return added, updated, skipped - updated
