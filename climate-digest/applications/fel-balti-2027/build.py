"""Fill the two official FEL forms (2026-27 round) and the separate bibliography sheet.

    python3 build.py FORMS_DIR OUT_DIR [contact.json]

FORMS_DIR holds the blank forms from ogmios.org/grants. contact.json (address, phone, email)
is optional and is never stored in this repo.
"""
import copy, json, os, sys
import docx
from docx.shared import Pt

SRC, OUT = sys.argv[1], sys.argv[2]
C = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
os.makedirs(OUT, exist_ok=True)

TITLE = "Balti: grandparents' stories recorded by young people for homes and schools"
assert len(TITLE) <= 150

BUDGET = [
    ("Thank-you payments to 24 elders", 24, 1500),
    ("Local travel and mobile data for 12 volunteers", 12, 4000),
    ("Food for one training day in Skardu (15 people)", 15, 800),
    ("Clip-on microphones, one for each district", 4, 2500),
    ("Balti language reviewer, hours", 40, 800),
    ("Illustrations, one for each story", 12, 1500),
    ("Printing the booklet, copies", 200, 300),
    ("Delivery and memory cards for 10 schools", 10, 1000),
]
TOTAL = sum(n * p for _, n, p in BUDGET)
RATE = 276.5                     # PKR per US dollar, 23 Dec 2026
USD = round(TOTAL / RATE)

SUMMARY = (
    "Balti is spoken in the high valleys of Baltistan, in northern Pakistan. It is a relative of Tibetan. "
    "On winter nights, families used to gather and listen to long stories. That habit has almost gone. Children go to "
    "school in Urdu and English, and researchers report that most children under thirteen cannot count in their "
    "mother tongue. In this project, twelve young volunteers will sit with twenty-four grandparents and record the "
    "stories they know. They will write them down, check them with the storytellers, and turn twelve into an illustrated "
    "Balti booklet with the recordings attached. Two hundred copies will go to the families and to ten schools. "
    "Each school will hold a story hour, where children learn numbers and family words from the voices of "
    "their own elders. The project ends on 21 December, the night of the Mayfung winter festival, with story evenings in "
    "four valleys. The recordings will be free to use, with the speakers' permission."
)

OBJECTIVES = [
    "Bring Balti stories back into conversation between grandparents and children, at home and in ten schools.",
    "Teach children the words they are losing first: numbers, names for relatives, and words for farm, food and winter.",
    "Train twelve young Balti speakers to record, write and share their own language.",
    "Keep the stories of 24 elders as clear recordings with checked text, open to the community and to researchers.",
]

COLLAB = (
    "The volunteers will come from the network of Young Shapers, the youth organisation that I founded in Gilgit-Baltistan in 2019 and led "
    "until 2022. The storytellers are elders in the volunteers' own villages in Skardu, Shigar, Kharmang and Ghanche. We will ask teachers "
    "who took part in our GreenClassrooms workshop to help us choose the ten schools."
)

CASE = {
    "2.": [
        "Balti (ISO 639-3: bft) is a Tibetic language of the Sino-Tibetan family. It is spoken mainly in four districts of "
        "Gilgit-Baltistan in Pakistan: Skardu, Shigar, Kharmang and Ghanche. There are smaller communities across the border "
        "in India, where the 2011 census counted 13,774 speakers [1]. Estimates of the total differ. A recent "
        "paper uses about 400,000 [2]. A calculation from the 2017 household survey and census gives about 566,000 in "
        "Gilgit-Baltistan [3]. UNESCO has listed Balti as vulnerable [4].",
        "The closest relatives of Balti are Purik, spoken around Kargil, and Ladakhi. Balti and Purik speakers largely understand each other [1], and some "
        "researchers count them as dialects of one language [5]. The languages next to it are not related. Shina is Indo-Aryan and Burushaski is an isolate. People use Urdu "
        "with neighbours from other valleys, and in offices, markets and schools. We who speak Balti see it as a language of our "
        "own. It is the everyday language of home and village, and of religious poetry and songs. Most of its speakers do not write it. "
        "Those who do mostly use Perso-Arabic letters, and some want to return to the older Tibetan script, Yige [4].",
        "The weak point is the step from grandparents to children. In a survey of 305 people who speak Balti as a first or second "
        "language, Hussain and Gill report that a majority of children under thirteen cannot count in their mother tongue and do not "
        "use its words for their relatives [6]. One person told them that the new generation \"feels shy\" to use local languages, "
        "and that at home many parents speak Urdu and English with their children. Another study tested forty Balti words with 200 people "
        "at three places of education in Skardu, and could not place any of the forty in its \"safe\" group [5]. A third describes how "
        "neighbours used to gather on long winter nights to hear stories, and says that this custom is no longer there. The tales now "
        "live mostly in books [7].",
        "Linguists have described Balti since Read's grammar of 1934, and there is a dictionary by Sprigg [8, 9]. In the last few years "
        "Balti speakers have also built digital resources: 17 hours of read sentences in Mozilla Common Voice, a first speech "
        "recognition model [2], an online dictionary and a small collection of folk tales in text. These are important. They are made of "
        "sentences read aloud and of written text. We have not found an open collection of Balti elders telling stories in "
        "their own voices, or anything of this kind made for children. A bibliography is attached on a separate sheet.",
    ],
    "3.": [
        "The aim is to have Balti stories told again between grandparents and children, and to leave behind material that keeps this going. "
        "The work will take nine months, from April to December 2027.",
        "Training (April). Twelve volunteers aged 18 to 25, three from each district and at least half of them women, meet for one day in Skardu. "
        "They practise asking for consent, placing a microphone, and listening without interrupting. They use their own phones and a free "
        "recording page that I have built. It asks for consent first, saves each recording on the phone, and works without a signal.",
        "Recording (May to July). Each volunteer records two elders they know, normally in their own village, for 10 to 20 minutes each. "
        "The elder chooses the story. We also record a list of 100 words from every district: numbers, names for relatives, the "
        "body, food, animals, farm work, snow and ice.",
        "Consent. Before recording, the volunteer explains the project in Balti. Each elder decides whether the recording is for everyone, for the "
        "community only, or for the family only, and whether to be named. They can change their mind at any time before printing. "
        "We leave out private and religious matters that a speaker does not want shared.",
        "Writing (August and September). Volunteers write the stories in Perso-Arabic script, because these are the letters children already learn for "
        "Urdu. Where it helps, they start from a draft made by the open speech model. It gets about one word in four wrong even on read "
        "sentences [2], so it is only a typing aid. Every line is corrected by ear, checked with the storyteller where possible, and then "
        "read by a Balti language reviewer.",
        "Booklet (October). We choose twelve stories, three from each district. A local artist draws one picture for each. The booklet has the "
        "Balti text, a short Urdu summary, the 100 words, and codes that open the recordings on a phone. Schools without "
        "internet get the recordings on a memory card.",
        "Use (November and December). Ten schools hold a story hour before the winter holidays, with one of the elders as a guest where possible. Each family "
        "receives booklets and is asked to tell one story a week at home. On 21 December, the night of Mayfung, we hold story evenings in the four districts.",
    ],
    "4.": [
        "At the end there will be: 24 recordings of elders, about five hours in total, with consent records and checked text for at least the twelve "
        "stories in the booklet; an illustrated booklet in 200 copies and as a free file; 100 words recorded in four districts; and ten school "
        "story hours and four story evenings.",
        "The first to benefit are about 300 children in ten schools, and the families of 24 storytellers. Twelve young people will have the skill to continue. "
        "Teachers will have something in Balti that they can use in class. Researchers and people who build language tools will have "
        "natural speech, which the existing collections do not have. We will offer the recordings that are open to everyone to a public archive, under a licence "
        "that lets anyone use them and names the speakers. FEL will receive copies of everything.",
        "We will check if it worked. Before the story hour and again four weeks later, we will ask a group of children in each school to count to "
        "ten in Balti and to name ten relatives. We will also ask families how often a story was told at home. We will publish both results, "
        "good or bad, in the final report, with recommendations for other valleys and languages.",
    ],
    "5.": [
        COLLAB,
        "The elders are the authors of their stories and will be named as authors if they wish. In every school the head teacher decides whether and how the story "
        "hour takes place. We will also invite the Department of Languages and Cultural Studies at the University of Baltistan, whose researchers wrote three of "
        "the studies used here, to comment on the word list and the spelling.",
    ],
    "6.": [
        f"We ask for USD {USD} (PKR {TOTAL:,} at PKR {RATE} to the dollar on 23 December 2026). The costs are:",
        "@BUDGET",
        "Payments to elders are a gift of thanks for their time. Volunteers live in the districts where they record, so travel is by local van. "
        "The reviewer needs about eight hours for each hour of recording. The printing price is our estimate for a 40-page booklet, and we will "
        "get three quotations. My own time, the volunteers' time, the phones and the software cost the project nothing. No other funding has been "
        "requested or received for this work.",
    ],
    "7.": [
        "I am a native Balti speaker from Gilgit-Baltistan. I founded the youth organisation Young Shapers and led it from 2019 to 2022. It reached "
        "more than 600 young people, and its Act Clean Fellowship supported 19 local projects in eight districts. Our GreenClassrooms workshop, with a grant "
        "of £2,000, reached more than 50 teachers. As a research fellow with Equitech Futures I carried out over 40 interviews in Urdu and Balti. "
        "I work in monitoring and evaluation at The Dawood Foundation. I hold a bachelor's degree in International Relations and have completed "
        "the studies for a master's in Business Analytics.",
    ],
}

BIB = [
    "Greater Kashmir. Balti: Protecting the language (gives the 2011 Census of India figure). https://www.greaterkashmir.com/opinion/balti-protecting-the-language",
    "Ali, M. (2026). BaltiVoice: A speech corpus and fine-tuned Whisper ASR system for the Balti language. arXiv:2606.03504 (version 3).",
    "Zaman, S. (2023). Treading the sacred linguistic landscape of Gilgit-Baltistan. Pamir Times, 23 December 2023.",
    "Khan, K. (2024). Speaking (for) Balti. The Express Tribune, May 2024. https://tribune.com.pk/story/2466158/speaking-for-balti",
    "Bano, N., Mir, A. R. and Issa, M. (2024). The extinction of words from use: A critical aspect of Balti language endangerment. Annals of Human and Social Sciences, 5(1), 182-195. https://doi.org/10.35484/ahss.2024(5-I)17",
    "Hussain, S. and Gill, A. (2023). From linguicism to language attrition: The changing language ecology of Gilgit-Baltistan. International Journal of Linguistics and Culture, 4(1), 1-18.",
    "Ali, P., Issa, M. and Naseem, M. (2023). Infusion of myth in reality: An application of Northrop Frye's theory of myth to Kesar... The Son of God by Abbas Kazmi. Pakistan Social Sciences Review, 7(3), 527-538. https://doi.org/10.35484/pssr.2023(7-III)43",
    "Read, A. F. C. (1934). Balti Grammar. London: Royal Asiatic Society.",
    "Sprigg, R. K. (2002). Balti-English English-Balti Dictionary. London: RoutledgeCurzon.",
]
FURTHER = [
    "Bielmeier, R. (1985). Das Märchen vom Prinzen Čobzaṅ: Eine tibetische Erzählung aus Baltistan. Sankt Augustin: VGH Wissenschaftsverlag.",
    "Zemp, M. (2018). A Grammar of Purik Tibetan. Leiden: Brill. https://doi.org/10.1163/9789004366312",
    "Mozilla Common Voice, Balti dataset (read sentences, 17 hours, 155 speakers). https://commonvoice.mozilla.org",
    "Balti Literature Corpus (2026), folk tales by Eunice Jones. Mozilla Data Collective.",
    "OpenBalti dictionary. https://openbalti.com",
]


def run(p, text, bold=None, size=10):
    r = p.add_run(text); r.font.name = "Arial"; r.font.size = Pt(size); r.bold = bold
    return r


def fill(doc, start, texts, size=10, after=3):
    """Write texts into the blank paragraphs after paragraph `start`, adding or removing as needed."""
    ps = doc.paragraphs
    blanks = []
    i = start + 1
    while i < len(ps) and not ps[i].text.strip():
        blanks.append(ps[i]); i += 1
    keep = blanks[0]
    last = None
    for k, t in enumerate(texts):
        if k < len(blanks) - 1 or (k == 0 and len(blanks) == 1):
            p = blanks[k]
        else:
            el = copy.deepcopy(keep._p)
            for c in list(el):
                if c.tag.endswith("}r"): el.remove(c)
            last._p.addnext(el)
            p = docx.text.paragraph.Paragraph(el, keep._parent)
        run(p, t, size=size); p.paragraph_format.space_after = Pt(after)
        last = p
    for b in blanks[len(texts):-1]:
        b._p.getparent().remove(b._p)
    return last


def find(doc, prefix):
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip().startswith(prefix): return i
    raise KeyError(prefix)


# ---------- application form
d = docx.Document(os.path.join(SRC, "ApplicationForm.docx"))
for key, val in [("Name:", "Syed Hasnain Akber"), ("Organisation:", "Independent (founder of the youth organisation Young Shapers, 2019 to 2022)"), ("Department:", "Not applicable"),
                 ("Address (for all", C.get("address", "")), ("Phone:", C.get("phone", "")), ("Email:", C.get("email", ""))]:
    if val: run(d.paragraphs[find(d, key)], val)
fill(d, find(d, "2. Title"), [TITLE])
fill(d, find(d, "3. Target"), ["Balti (ISO 639-3: bft), a Tibetic language. Skardu, Shigar, Kharmang and Ghanche districts, Gilgit-Baltistan, Pakistan."])
fill(d, find(d, "4. Objectives"), [f"{i}. {o}" for i, o in enumerate(OBJECTIVES, 1)])
fill(d, find(d, "5. Summary"), [SUMMARY])
fill(d, find(d, "6. Resources"), [f"{n}: {q} x PKR {p:,} = PKR {q*p:,}" for n, q, p in BUDGET], after=1)
p = d.paragraphs[find(d, "TOTAL REQUESTED:")]; run(p, f" 226,000 (USD {USD})" if TOTAL == 226000 else 1 / 0)
p = d.paragraphs[find(d, "Currency:")]; run(p, f" Pakistani rupees (PKR). USD 1 = PKR {RATE} on 23 December 2026")


def swap(p, old, new):
    rs = [r for r in p.runs]; t = "".join(r.text for r in rs)
    assert old in t, t
    rs[0].text = t.replace(old, new)
    for r in rs[1:]: r.text = ""


p = d.paragraphs[find(d, "I wish the grant")]; t = p.text; swap(p, t[t.index("(date)"):], "(date) 1 April 2027")
p = d.paragraphs[find(d, "The project duration")]; swap(p, p.text, "The project duration will be 9 months")
fill(d, find(d, "8. Collaborations"), [COLLAB])
run(d.paragraphs[find(d, "9. Other support")], " No other support has been provided or requested.").bold = False
d.save(os.path.join(OUT, "BaltiAF.docx"))

# ---------- case for support
d = docx.Document(os.path.join(SRC, "Caseforsupport.docx"))
fill(d, find(d, "1. Title"), [TITLE])
for k in ["7.", "6.", "5.", "4.", "3.", "2."]:
    texts = []
    for t in CASE[k]:
        texts += [f"{n}: {q} x {p:,} = {q*p:,}" for n, q, p in BUDGET] if t == "@BUDGET" else [t]
    fill(d, find(d, k), texts, size=10, after=4)
# budget lines close together
for p in d.paragraphs:
    if any(p.text.startswith(n + ":") for n, _, _ in BUDGET): p.paragraph_format.space_after = Pt(0); p.paragraph_format.left_indent = Pt(12)
    for lead in ["Training (April).", "Recording (May to July).", "Consent.", "Writing (August and September).", "Booklet (October).", "Use (November and December)."]:
        if p.text.startswith(lead):
            r = p.runs[0]; rest = r.text[len(lead):]; r.text = lead; r.bold = True; run(p, rest)
d.save(os.path.join(OUT, "BaltiCS.docx"))
words = sum(len(t.split()) for v in CASE.values() for t in v if t != "@BUDGET") + sum(len(n.split()) + 5 for n, _, _ in BUDGET)

# ---------- bibliography on its own sheet
d = docx.Document()
s = d.sections[0]; s.page_width, s.page_height = docx.shared.Cm(21), docx.shared.Cm(29.7)
p = d.add_paragraph(); run(p, "Bibliography", True, 13)
p = d.add_paragraph(); run(p, f"Case for Support: {TITLE}. Applicant: Syed Hasnain Akber")
for i, b in enumerate(BIB, 1): p = d.add_paragraph(); run(p, f"[{i}] {b}"); p.paragraph_format.space_after = Pt(4)
p = d.add_paragraph(); run(p, "Further work on Balti and Purik", True)
for b in FURTHER: p = d.add_paragraph(); run(p, b); p.paragraph_format.space_after = Pt(4)
d.save(os.path.join(OUT, "BaltiBibliography.docx"))

print("title", len(TITLE), "chars; summary", len(SUMMARY.split()), "words; case", words, "words; qualifications",
      len(CASE["7."][0].split()), "words; total PKR", TOTAL, "USD", USD)
