"""Project description and budget for the Language Legacies portal, as PDF. python3 build.py"""
import os
import subprocess

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
TITLE = "Balti in four valleys and two generations"
RATE = 276.5  # PKR per US dollar, 23 Dec 2026
BUDGET = [
    ("Payment to speakers", 32, 8, "32 people, about one hour each (PKR 2,200)"),
    ("Student assistants", 48, 9, "8 students from the valleys, 6 days each (PKR 2,500 a day)"),
    ("Travel inside Baltistan", 4, 50, "van hire and fuel, one round for each valley"),
    ("Project lead: Karachi to Skardu and back", 1, 200, "one return journey"),
    ("Project lead: room and food", 10, 15, "10 nights in the four valleys"),
    ("Sound recorders", 2, 110, "Zoom H1essential or similar, 24-bit or better"),
    ("Headset microphones", 2, 40, "same distance from the mouth for every speaker"),
    ("Memory cards and one external drive", 1, 50, "two copies of everything from the first day"),
    ("Linguist, as a consultant", 8, 35, "word list, training day, checks of the phonetic transcription"),
    ("Word cards and listening sheets for ten schools", 10, 12, "printing"),
]
TOTAL = sum(n * p for _, n, p, _ in BUDGET)

ABSTRACT = (
    "Balti is a Tibetic language of northern Pakistan. It has several hundred thousand speakers, but local researchers report that most children under thirteen can no longer count in it. "
    "This project records what is being lost, and where. In four valleys (Skardu, Shigar, Khaplu and Kharmang), 16 grandparents and 16 young adults will say the same 200 words, tell the same short fable, and tell one story of their own choice. "
    "The recordings will be made with consent, on good equipment, by students from the valleys. The result is an open collection of about twelve hours with word-by-word sound files and transcription, "
    "the first we know of that covers four valleys and two generations of Balti in the same way. Linguists can use it to describe sound change and dialects. Ten schools will receive word cards with the voices of their own elders."
)
SECTIONS = [
    ("The state of the language", [
        "Balti (ISO 639-3: bft) is spoken in Skardu, Shigar, Ghanche and Kharmang districts of Gilgit-Baltistan, and by smaller communities in Ladakh. Estimates run from about 400,000 speakers [1] to 566,000 [2]. By number, it is not a small language. UNESCO lists it as vulnerable [3]. We think the word is too mild for what is happening between parents and children.",
        "Hussain and Gill surveyed 305 people who speak Balti as a first or second language. They report that a majority of children under thirteen cannot count in their mother tongue and do not use its words for their relatives [4]. A test of forty Balti words with 200 people at three places of education in Skardu could not place one of them in the study's \"safe\" group [5]. If children do not learn the numbers and the names of their relatives, one or two generations are enough.",
    ]),
    ("The support it has", [
        "Schools teach in Urdu and English. We know of no school that teaches in Balti and of no public budget for it. The University of Baltistan has a Department of Languages and Cultural Studies, whose researchers wrote the studies above. Volunteers teach the old Tibetan-based script, Yige, at weekends [3]. Balti speakers have recorded 17 hours of read sentences for Mozilla Common Voice, and one of them trained a first speech recognition model on it [1]. Older descriptions exist, above all Read's grammar (1934) and Sprigg's dictionary (2002), which is based on the dialects of Khaplu and Skardu.",
        "What we have not found is a collection that lets anyone compare valleys or generations. That is the gap this project fills.",
    ]),
    ("What we will record", [
        "Speakers. 32 people: in each valley four aged 65 or older and four aged 18 to 25, half of them women. All of them grew up in the valley and speak Balti at home.",
        "Material, the same for everybody. (a) 200 words, each said three times: numbers, relatives, body, food, animals, farm work, snow and ice, and the forty words of the 2024 study, chosen with a linguist so that every consonant, vowel and initial cluster appears. Pictures and questions are used, never a written Balti word. (b) \"The North Wind and the Sun\", heard in Urdu and retold in Balti. It is the text used for the Illustrations of the IPA. (c) One story, memory or proverb of the speaker's own choice, about ten minutes.",
        "Sound. A quiet room, a headset microphone at a fixed distance, uncompressed WAV at 48 kHz and 24 bit. Every session has a data sheet with valley, village, age group, gender and other languages.",
        "What is made from it. One sound file for each word and speaker, with broad phonetic transcription and meaning. The fables and the 32 stories, cut into sentences, in Perso-Arabic script with Urdu and English translation, in ELAN files. A table that shows for each word who knew it, in which valley and in which generation.",
    ]),
    ("Value for the community", [
        "The voices belong to grandparents whom the children know. Ten schools will receive word cards and listening sheets with the numbers, the names for relatives and forty more words, each with a code that plays it in the local pronunciation. Families receive their own recordings. The table of known and forgotten words shows teachers which words to start with. Baltis who live in Karachi and Lahore and no longer speak the language can hear how it sounds in their own valley.",
        "The eight student assistants are speakers of Balti. They will learn to record, to cut and to transcribe, and the word list and method stay with them for other valleys.",
    ]),
    ("Contribution to linguistics", [
        "Balti keeps many initial consonants and clusters of written Tibetan that most modern Tibetan varieties have lost [6], so its sounds matter for the history of the whole family. With the same words from two generations we can see which clusters the young simplify and which words they replace with Urdu ones. With four valleys we can separate change from old dialect difference. The recordings of the fable and the word list follow the format of the Illustrations of the IPA, and we would welcome the co-funding of the International Phonetic Association for this part. The size of the sample is small. It can show clear differences, and it cannot give exact shares for the whole population. We will say so.",
    ]),
    ("Archive, consent and review", [
        "Files are named by a fixed code. Metadata follow the OLAC fields. Recordings that speakers open to everyone will be placed on Zenodo with a DOI and a CC BY licence. Zenodo accepts deposits from anyone at no cost, so no letter from an archive is attached. A copy will be offered to the University of Baltistan.",
        "I am not based at a university, so there is no review board. Each speaker hears in Balti what the project is, chooses who may listen (everyone, the community, or the family only) and whether to be named, and gives consent on the recording. They can withdraw. All speakers are adults. I have built a small recording page for phones that asks for this consent before anything can be recorded and keeps the three groups of files apart. It will be used for the sessions' consent and data sheets.",
    ]),
    ("Time", [
        "June 2027: word list with the linguist, training day in Skardu, two test sessions. July and August: recording, two weeks for each valley. September to December: cutting, transcription, translation, checks. January to March 2028: word cards in schools, families receive their recordings, public files. April and May 2028: report to the Fund and to the community.",
    ]),
    ("Who does the work", [
        "I am a native speaker of Balti from Gilgit-Baltistan, and I work in monitoring and evaluation. As a research fellow with Equitech Futures in 2024, I carried out more than 40 interviews in Urdu and Balti in the region. I founded the youth organisation Young Shapers and led it from 2019 to 2022. It reached more than 600 young people in Gilgit-Baltistan and Chitral and supported 19 local projects in eight districts. The assistants will be found through this network. I am not a phonetician, so the word list and the phonetic transcription are checked by a linguist, who is in the budget.",
    ]),
]
REFS = [
    "Ali, M. (2026). BaltiVoice: A speech corpus and fine-tuned Whisper ASR system for the Balti language. arXiv:2606.03504.",
    "Zaman, S. (2023). Treading the sacred linguistic landscape of Gilgit-Baltistan. Pamir Times, 23 December.",
    "Khan, K. (2024). Speaking (for) Balti. The Express Tribune, May.",
    "Hussain, S. and Gill, A. (2023). From linguicism to language attrition. International Journal of Linguistics and Culture, 4(1), 1-18.",
    "Bano, N., Mir, A. R. and Issa, M. (2024). The extinction of words from use. Annals of Human and Social Sciences, 5(1), 182-195.",
    "Morphophonological Analysis of Balti Nominal and Verbal Systems. PhD thesis, Trinity College Dublin. https://www.tara.tcd.ie/items/24188eb5-0d43-4095-8545-3cdc134f6795",
]
OTHER = ("Other support: none received. One related application: Foundation for Endangered Languages, USD 817, for an illustrated story booklet for children (decision on 28 February 2027). "
         "If both are funded, the same volunteers will be trained once, and no cost will be paid twice.")


def new():
    d = docx.Document(); s = d.sections[0]
    s.page_width, s.page_height, s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(21), Cm(29.7), Cm(2.1), Cm(2.1), Cm(1.9), Cm(1.8)
    n = d.styles["Normal"]; n.font.name, n.font.size = "Calibri", Pt(10.5); n.paragraph_format.space_after = Pt(5); n.paragraph_format.line_spacing = 1.04
    p = d.add_paragraph(); r = p.add_run(TITLE); r.bold, r.font.size = True, Pt(15); p.paragraph_format.space_after = Pt(1)
    return d


def save(d, name):
    f = os.path.join(HERE, name + ".docx"); d.save(f)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", HERE, f], check=True, capture_output=True)
    os.remove(f)


d = new(); d.add_paragraph("Project description · Language Legacies 2027 · Balti (bft)").paragraph_format.space_after = Pt(6)
for h, ps in SECTIONS:
    p = d.add_paragraph(); r = p.add_run(h); r.bold, r.font.size = True, Pt(11.5); p.paragraph_format.space_before, p.paragraph_format.space_after, p.paragraph_format.keep_with_next = Pt(7), Pt(2), True
    for t in ps:
        p = d.add_paragraph(); head = next((x for x in ("Speakers.", "Material, the same for everybody.", "Sound.", "What is made from it.") if t.startswith(x)), None)
        if head: p.add_run(head).bold = True; t = t[len(head):]
        p.add_run(t)
p = d.add_paragraph(); p.add_run("Sources").bold = True; p.paragraph_format.space_before = Pt(7); p.paragraph_format.space_after = Pt(1)
for i, t in enumerate(REFS, 1):
    p = d.add_paragraph(); r = p.add_run(f"[{i}] {t}"); r.font.size = Pt(9); p.paragraph_format.space_after = Pt(1)
save(d, "Akber_Project_Description")

d = new(); d.add_paragraph(f"Budget · Language Legacies 2027 · all amounts in US dollars (PKR {RATE} = USD 1 on 23 December 2026)")
t = d.add_table(rows=1, cols=5); t.style, t.autofit = "Light Grid Accent 1", False
for c, x in zip(t.rows[0].cells, ("Item", "Number", "Unit cost", "Total", "How it was calculated")): c.text = x
for n, q, p_, why in BUDGET:
    for k, (c, x) in enumerate(zip(t.add_row().cells, (n, str(q), str(p_), f"{q * p_:,}", why))):
        c.text = x
        if 0 < k < 4: c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
r = t.add_row().cells; r[0].text, r[3].text = "Total requested", f"{TOTAL:,}"; r[3].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
for row in t.rows:
    for c, w in zip(row.cells, (4.7, 1.7, 1.9, 1.7, 6.8)): c.width = Cm(w)
d.add_paragraph().paragraph_format.space_after = Pt(2)
d.add_paragraph("Prices are estimates from December 2026. The project lead's time, the software and the public archive cost nothing. No overhead is asked for.")
d.add_paragraph(OTHER)
save(d, "Akber_Budget")
open(os.path.join(HERE, "abstract.txt"), "w").write(ABSTRACT + "\n")
print("abstract", len(ABSTRACT.split()), "words; description", sum(len(x.split()) for _, ps in SECTIONS for x in ps), "words; total USD", TOTAL)
