import genanki
import os
from utils.constants import kofi_css, templates, ge_deck_id, ge_deck_name
from utils.helpers import (
    parse_verb_file,
    get_konjunktiv1_forms,
    get_tags,
    make_note,
    order_notes,
    verb_summary,
    auxiliary_verbs,
)
from utils.constants import modal_verbs


def get_sentence_template(tense, form, infinitive, person="", auxiliary="", context=""):
    """Returns (header, sentence) where sentence contains the cloze field content."""
    # Konjunktiv I has "Er sagt, dass …" before the person — no capitalization there
    if tense == "Konjunktiv I":
        person_display = person
    else:
        person_display = person[:1].upper() + person[1:] if person else ""
    person_with_space = f"{person_display} " if person else ""
    auxiliary_with_space = f"{auxiliary} " if auxiliary else ""

    # Context goes before the verb in SOV positions (dass-clause, Perfekt, Infinitiv_zu_obj); after elsewhere
    if context:
        if tense in ("Konjunktiv I", "Partizip II", "Infinitiv_zu_obj"):
            context_html = f'<span class="de_hint">{context}</span> '
        else:
            context_html = f' <span class="de_hint">{context}</span>'
    else:
        context_html = ""

    header_template, sentence_template = templates.get(tense, ("", ""))
    header = header_template.format(
        form, infinitive, person_with_space, auxiliary_with_space, person, context_html
    )
    sentence = sentence_template.format(
        form, infinitive, person_with_space, auxiliary_with_space, person, context_html
    )
    return header, sentence


def create_anki_deck(verb_data):
    kofi_model = genanki.Model(
        model_id=391834738,
        name="Kofi German Conjugation Model",
        fields=[
            {"name": "Sentence"},
            {"name": "Header"},
            {"name": "UUID"},
            {"name": "Notes"},
        ],
        templates=[
            {
                "name": "Cloze",
                "qfmt": "{{Header}}<br>{{cloze:Sentence}}",
                "afmt": """{{Header}}<br>{{cloze:Sentence}}<br>
            [anki:tts lang=de_DE]{{cloze:Sentence}}[/anki:tts]
            <div class="back">
            {{#Notes}}
            <br /><br />
            &mdash;<br />
            {{Notes}}
            <br />
            &mdash;<br />
            {{/Notes}}

            {{#Tags}}
            <span class='tag_SECTION'>
            tags: <span class='tags'>{{Tags}}</span>
            </span>
            {{/Tags}}
            </div>""",
            }
        ],
        css=kofi_css,
        model_type=genanki.Model.CLOZE,
    )

    with open("results.txt", "w+") as file:

        all_notes = []
        for verb_name, note, aux, context, conjugations in verb_data:

            file.write(f"VERB: {verb_name}\n")
            file.write(f"NOTE: {note}\n")
            for tense, conjs in conjugations.items():

                # PARTIZIP I and PARTIZIP II
                if tense in ["Partizip I", "Partizip II"]:
                    forms = conjs.split()

                    for form in forms:
                        form = form.translate({ord(i): None for i in "!,"})
                        if tense == "Partizip II":
                            header, sentence = get_sentence_template(tense, form, verb_name, auxiliary=aux, context=context)
                        else:
                            header, sentence = get_sentence_template(tense, form, verb_name)
                        file.write(f"{header}<br>{sentence}\n")
                        tags = get_tags(tense, verb_name)
                        all_notes.append(make_note(kofi_model, header, sentence, note, tags))
                else:

                    forms = conjs.split()
                    for i in range(0, len(forms), 2):
                        person = forms[i].translate({ord(i): None for i in "!,"})
                        form = forms[i + 1].translate({ord(i): None for i in "!,"})
                        # IMPERATIVS
                        if tense == "Imperativs":
                            singular = person
                            plural = form
                            for i, imperativ in enumerate([singular, plural]):
                                subject = "du" if i == 0 else "ihr/Sie"
                                header, sentence = get_sentence_template(
                                    tense, imperativ, verb_name, person=subject, context=context
                                )
                                tags = get_tags(tense, verb_name, subject)
                                all_notes.append(make_note(kofi_model, header, sentence, note, tags))
                                file.write(f"{header}<br>{sentence}\n")
                            continue

                        header, sentence = get_sentence_template(tense, form, verb_name, person, context=context)
                        file.write(f"{header}<br>{sentence}\n")
                        tags = get_tags(tense, verb_name, person)
                        if "–" in sentence:
                            continue

                        all_notes.append(make_note(kofi_model, header, sentence, note, tags))

            # KONJUNKTIV I — derived from infinitive stem (only for persons present in Präsens)
            praesens = conjugations["Präsens"].split()
            valid_persons = {
                praesens[i].strip("!,")
                for i in range(0, len(praesens), 2)
                if praesens[i + 1].strip("!,") != "–"
            }
            for person, form in get_konjunktiv1_forms(verb_name).items():
                if person not in valid_persons:
                    continue
                header, sentence = get_sentence_template("Konjunktiv I", form, verb_name, person, context=context)
                file.write(f"{header}<br>{sentence}\n")
                tags = get_tags("Konjunktiv I", verb_name, person)
                all_notes.append(make_note(kofi_model, header, sentence, note, tags))


            # INFINITIV — contrast 3rd-person present vs infinitive for all verbs
            third_person_present = conjugations["Präsens"].split()[5]
            aux_objects = {"sein": "pünktlich", "haben": "Geduld", "werden": "Lehrer"}
            if verb_name in modal_verbs:
                inf_tense = "Infinitiv_modal"
                inf_context = ""
            elif verb_name in auxiliary_verbs:
                inf_tense = "Infinitiv_zu_obj"
                inf_context = aux_objects[verb_name]
            else:
                inf_tense = "Infinitiv"
                inf_context = ""
            header, sentence = get_sentence_template(
                inf_tense, verb_name, third_person_present, context=inf_context
            )
            file.write(f"{header}<br>{sentence}\n")
            tags = get_tags("Infinitiv", verb_name)
            all_notes.append(make_note(kofi_model, header, sentence, note, tags))

    ordered_notes = order_notes(all_notes)
    my_deck = genanki.Deck(deck_id=ge_deck_id, name=ge_deck_name)
    verb_summary(ordered_notes)

    for note, _ in ordered_notes:
        my_deck.add_note(note)

    return my_deck


# Main execution
verb_data = parse_verb_file("Konjugationen.txt")
anki_deck = create_anki_deck(verb_data)
genanki.Package(anki_deck).write_to_file("kofi_german_conjugation.apkg")
