import genanki
from .constants import modal_verbs, tense_order, person_order

# sein/haben/werden come first, then modals, then all other verbs
auxiliary_verbs = ["sein", "haben", "werden"]
priority_order = auxiliary_verbs + modal_verbs


def parse_verb_file(filename):
    with open(filename, 'r', encoding='utf-8') as file:
        content = file.read()

    # Splitting by "####" to get each verb block
    verbs = content.split("####")[1:]
    verb_data = []

    for verb in verbs:
        lines = verb.strip().split("\n")
        if lines:
            # Extract verb name from the first line,
            # assuming it's formatted as 'zu [verb]'
            verb_name = lines[0].strip().split('zu ')[-1].strip()

            note = ""
            aux = "hat"
            context = ""
            conjugations = {}

            for line in lines[1:]:
                if line.startswith("Note:"):
                    note = line[5:].strip()
                elif line.startswith("Aux:"):
                    aux = line[4:].strip()
                elif line.startswith("Kontext:"):
                    context = line[8:].strip()
                elif ':' in line:
                    tense, conj = line.split(":", 1)
                    conjugations[tense.strip()] = conj.strip()

            verb_data.append((verb_name, note, aux, context, conjugations))
    return verb_data


def verb_summary(ordered_notes):
    verb_count = {}
    for note_tuple in ordered_notes:
        note = note_tuple[0]
        verb_tag = next((tag for tag in note.tags if tag.startswith('verb:')), None)
        if verb_tag:
            verb = verb_tag.split(':')[1]
            verb_count[verb] = verb_count.get(verb, 0) + 1

    with open("summary_ordered.txt", "w", encoding="utf-8") as file:
        for i, (verb, count) in enumerate(verb_count.items(), start=1):
            file.write(f"{i}. {verb.capitalize()}: {count} cards\n")


def get_konjunktiv1_forms(infinitive):
    """Derive Konjunktiv I forms from the infinitive stem + standard endings."""
    special = {
        "sein": {"ich": "sei", "du": "seiest/seist", "er": "sei",
                 "wir": "seien", "ihr": "seiet", "Sie": "seien"},
        "haben": {"ich": "habe", "du": "habest", "er": "habe",
                  "wir": "haben", "ihr": "habet", "Sie": "haben"},
        "werden": {"ich": "werde", "du": "werdest", "er": "werde",
                   "wir": "werden", "ihr": "werdet", "Sie": "werden"},
    }
    if infinitive in special:
        return special[infinitive]
    stem = infinitive[:-2] if infinitive.endswith("en") else infinitive[:-1]
    return {
        "ich": stem + "e",
        "du":  stem + "est",
        "er":  stem + "e",
        "wir": stem + "en",
        "ihr": stem + "et",
        "Sie": stem + "en",
    }


def get_tags(tense, verb, subject=None):

    if tense == "Ind. Präteritum":
        tense = "Indikativ Präteritum"
    elif tense == "Sub. Präteritum":
        tense = "Konjunktiv II Präteritum"
    tense = tense.replace(" ", "_")
    tags = [f"tense:{tense}", f"verb:{verb}"]

    if verb.endswith("en"):
        tags.append("ends_in_en")
    elif verb.endswith("ern"):
        tags.append("ends_in_ern")
    elif verb.endswith("eln"):
        tags.append("ends_in_eln")

    if subject is not None:
        if subject == "er":
            tags.append("person:er/sie/es")
        elif subject == "Sie":
            tags.append("person:sie/Sie")
        else:
            tags.append(f"person:{subject}")

    if verb in modal_verbs:
        tags.append("modal_verb")
    return tags


def order_notes(notes):
    custom_tense_order = []
    for str in tense_order:
        custom_tense_order.append(str.replace("tag:", ""))

    # Group notes by verb
    verb_groups = {}
    for note in notes:
        verb_tag = next(
            (tag for tag in note[0].tags if tag.startswith("verb:")), None)
        verb = verb_tag.split(":")[1] if verb_tag else None
        if verb:
            if verb not in verb_groups:
                verb_groups[verb] = []
            verb_groups[verb].append(note)

    # Sort function based on tense and person
    def sort_key(note):
        tense_tag = next(
            (tag for tag in note[0].tags if tag.startswith("tense:")), None)
        tense = tense_tag.split(":")[1] if tense_tag else None
        person_tag = next(
            (tag for tag in note[0].tags if tag.startswith("person:")), None)
        person = person_tag.split(":", 1)[1] if person_tag else None
        tense_index = custom_tense_order.index(
            tense) if tense in custom_tense_order else len(custom_tense_order)
        person_index = person_order.index(
            person) if person in person_order else len(person_order)
        return tense_index, person_index

    # Sort within each verb group
    for verb, notes in verb_groups.items():
        notes.sort(key=sort_key)

    # Prioritize: auxiliary verbs first, then modals, then alphabetical file order
    sorted_notes = []
    for verb in priority_order:
        if verb in verb_groups:
            sorted_notes.extend(verb_groups[verb])
            del verb_groups[verb]

    # Process remaining verbs in file order
    for verb, notes in verb_groups.items():
        sorted_notes.extend(notes)

    return sorted_notes


def make_note(model, header, sentence, note, tags):

    # Extract tense name from tags
    tense_name = next((tag.replace("tense:", "") for tag in tags if "tense:" in tag), None)
    person = next((tag.split(":", 1)[1] for tag in tags if tag.startswith("person:")), None)
    verb = next((tag.split(":", 1)[1] for tag in tags if tag.startswith("verb:")), None)

    my_note = genanki.Note(
        model=model,
        fields=[sentence, header, f"{verb}:{tense_name}:{person}", note],
        tags=tags,
        guid=genanki.guid_for(verb, tense_name, person),
    )

    # Metadata to order cards later
    metadata = {
        'is_modal': any(tag == "modal_verb" for tag in tags),
        'tense': tense_name,
        'person': person,
        'verb': verb,
    }

    return (my_note, metadata)
