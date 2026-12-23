"""Reported opening dates, typed in by hand from the sources listed. Run to rewrite data/reported_openings.csv.
check: "page read" = the page was opened on 23 Dec 2026 and the quote copied from it;
       "search snippet" = the quote is the page text shown by the search tool that day, the page itself was not opened;
       "research agent" = found and quoted by an automated web research run that day, not re-read by hand.
date_basis: "stated" = the report names the opening day; "report date" = only the date of the report is known."""
import csv, os
ROWS = [
 # road, year, opening_date, date_basis, opened_for, quote, publisher, published, url, check, note
 ("babusar", 2026, "2026-05-25", "stated", "tourists, one-way at first",
  "Babusar Pass was reopened for tourists on Monday, May 25, 2026, allowing traffic to resume on the seasonal route that links Kaghan Valley with Chilas",
  "Pakistan Today", "2026-05-25", "https://www.pakistantoday.com.pk/2026/05/25/babusar-pass-opens-for-tourists-after-seasonal-closure", "search snippet",
  "Closed again until 6 June 'for complete snow clearance' after the one-way opening caused jams (APP, 4 June 2026, https://www.app.com.pk/kp/babusar-top-road-closed-until-june-6-for-complete-snow-clearance)."),
 ("babusar", 2025, "2025-05-22", "stated", "all traffic",
  "An official of district administration said that traffic on both sides was allowed on Thursday.",
  "Dawn", "2025-05-24", "https://www.dawn.com/news/1912925", "search snippet",
  "Same report: 'was reopened to traffic on Friday after remaining closed for seven months'. The Nation, 22 May 2025: 'has been reopened for all types of traffic following a six-month closure'."),
 ("babusar", 2024, "2024-06-10", "stated", "light traffic (one report says all traffic)",
  "The Government of Gilgit-Baltistan has announced the reopening of the Babusar-Naran Road for light traffic starting today, June 10, 2024.",
  "INCPak", "2024-06-11", "https://www.incpak.com/gilgit/babusar-naran-road-now-open-for-light-traffic", "search snippet",
  "Pakistan Today (INP), 10 June 2024, page read: 'is now open to all traffic' (https://www.pakistantoday.com.pk/2024/06/10/traffic-resumes-on-babusar-naran-highway-welcoming-tourists-back)."),
 ("babusar", 2023, "2023-06-12", "stated", "all traffic (light traffic from the Mansehra side a few days earlier)",
  "the Gilgit-Baltistan authorities are all set to reopen Babursar Pass on Monday ahead of the tourist season",
  "Dawn", "2023-06-11", "https://www.dawn.com/news/1759060", "page read",
  "Same report: 'the road has been opened for light traffic from Mansehra a few days ago, but the authorities in Diamer did not open it amid threats of snow avalanches'. The date used is the first day traffic could cross the pass."),
 ("babusar", 2022, "2022-05-16", "stated", "routine traffic",
  "After a long gap of six months, National Highway Authority (NHA) Monday has cleared and opened Naran Babusar Top road for routine traffic.",
  "APP via UrduPoint", "2022-05-16", "https://www.urdupoint.com/en/pakistan/nha-opens-naran-babusar-top-road-after-six-mo-1511208.html", "research agent", ""),
 ("babusar", 2021, "2021-06-08", "report date", "tourists",
  "After six months, the National Highway Administration and the Kaghan Development Agency reopened the Babusar Top to tourists.",
  "pakistantourntravel.com (travel blog)", "2021-06-08", "https://pakistantourntravel.com/2021/06/08/babusar-top-opens-now/", "research agent", "Weak source: a travel blog, and only the date of the post is known."),
 ("babusar", 2019, "2019-06-16", "stated", "light traffic",
  "The Naran Chilas road via Babusar top will be opened for light traffic from tomorrow (Sunday).",
  "Such TV", "2019-06-15", "https://www.suchtv.pk/pakistan/gilgit-baltistan/item/87628-naran-chilas-road-via-babusar-top-will-be-opened-for-traffic-from-sunday.html", "page read",
  "Dawn, 18 June 2019: 'The National Highway Authority on Monday reopened the Mansehra-Naran-Jalkhad Road to traffic after seven months closure by clearing snow' (https://www.dawn.com/news/1488861)."),
 ("babusar", 2018, "2018-06-04", "stated", "light traffic",
  "An official of the Diamer district administration told Dawn on Wednesday that the pass had been cleared for light traffic on Monday.",
  "Dawn", "2018-06-07", "https://www.dawn.com/news/1412603/babusar-pass-reopens-to-light-traffic", "page read", ""),
 ("deosai", 2026, "2026-05-11", "report date", "tourists (road from Skardu to the plains)",
  "After remaining closed for several months due to harsh winter conditions, the road leading to the Deosai Plains has finally been reopened for tourists.",
  "Pamir Times (social media post)", "2026-05-11", "https://www.instagram.com/reel/DYNaWiRFAp3/", "research agent",
  "Covers the Skardu approach, not the whole crossing to Chilam."),
 ("shandur", 2023, "2023-03-15", "report date", "4x4 vehicles only",
  "The road between Chitral and Gilgit-Baltistan, which remains blocked in the winter, is now open but only for 4x4 vehicles.",
  "Chitral Today", "2023-03-15", "https://chitraltoday.net/2023/03/15/shandur-road-opens-after-winter-closure/", "page read",
  "Same report: 'there was still heavy snow on the road'."),
 ("shandur", 2019, "2019-04-22", "stated", "vehicular traffic",
  "The communication and works department on Monday opened the Shandur Pass to vehicular traffic after clearing snow from the area situated at an elevation of 10,230 feet.",
  "Dawn", "2019-04-23", "https://www.dawn.com/news/1477786/shandur-pass-reopens-to-vehicular-traffic", "research agent",
  "The page did not load when I tried to open it. Chitral News, 20 April 2019: 'Shandur pass snow has been cleared to open the road for light traffic'."),
 ("burzil", 2024, "2024-03-22", "report date", "army route clearance in late winter",
  "Burzil Pass has been reopened in Gilgit-Baltistan after successful route clearance operation by Pakistan Army.",
  "Radio Pakistan", "2024-03-22", "https://www.radio.gov.pk/22-03-2024/pakistan-army-opens-burzil-pass-in-gilgit-baltistan", "research agent",
  "Not a seasonal opening: the pass 'was closed on the 18th of last month due to heavy winter snowfall' and the army cut it open. Left out of the comparison."),
 ("burzil", 2023, "2023-03-12", "report date", "army route clearance in late winter",
  "Pakistan Army has opened the snow-clad Burzil Pass in Gilgit-Baltistan for traffic after hectic efforts in biting cold weather.",
  "Radio Pakistan", "2023-03-12", "https://www.radio.gov.pk/12-03-2023/pakistan-army-opens-snow-clad-burzil-pass-in-gilgit-baltistan", "research agent", "Left out of the comparison."),
 ("khunjerab", 2024, "2024-04-01", "stated", "passengers and trade (border, by agreement)",
  "Since the resumption of passenger customs clearance on April 1 this year, the Pass has witnessed a steady increase in traffic.",
  "China Economic Net", "2024-12-03", "http://en.ce.cn/Insight/202412/03/t20241203_39223398.shtml", "research agent", "Border date, set by agreement. Left out of the comparison."),
 ("khunjerab", 2023, "2023-04-03", "stated", "all kinds of traffic (border)",
  "Khunjerab Pass between Pakistan and China is being re-opened for all kinds of traffic today after almost three years.",
  "Radio Pakistan", "2023-04-03", "https://www.radio.gov.pk/03-04-2023/khunjerab-pass-bw-pakistan-china-being-re-opened-for-all-kinds-of-traffic-today", "research agent", "Closed for Covid-19 before this. Left out of the comparison."),
 ("khunjerab", 2022, "2022-04-01", "stated", "trade only (border)",
  "a key land border crossing between Pakistan and China at Khunjerab is being reopened for trade activities from April 1",
  "Dawn", "2022-03-27", "https://www.dawn.com/news/1682025/closed-since-2019-khunjerab-to-reopen-for-trade-from-1st", "research agent", "Left out of the comparison."),
 ("khunjerab", 2021, "2021-05-31", "stated", "trade and travel (border)",
  "After keeping the border remaining closed for over a year, Pakistan and China opened the Khunjerab Pass route for trade and travel activities on Monday.",
  "Profit by Pakistan Today", "2021-05-31", "https://profit.pakistantoday.com.pk/2021/05/31/khunjerab-pass-opened-for-trade-travel", "research agent", "Late because of Covid-19, not snow. Left out of the comparison."),
 ("khunjerab", 2019, "2019-04-01", "stated", "trade and travel (border)",
  "As per the agreement signed between Pakistan and China, the border closes on 1st December every year and re-opens on 1st April every year.",
  "The News International", "2019-04-01", "https://www.thenews.com.pk/latest/452061-khunjerab-top-opens-for-trade-and-travel-on-1st-april", "research agent", "Left out of the comparison."),
]
KHUNJERAB_NOTE = ("khunjerab", "", "", "agreement", "trade and travel, all year since December 2024",
  "operation of the Khunjerab-Sost border crossing are hence forth expanded from 1st April - 30th November each year to year-round operation",
  "Arab News, quoting the official statement", "2024-12", "https://www.arabnews.pk/pakistan/traders-welcome-decision-to-keep-khunjerab-pass-linking-pakistan-china-open-year-round-2581513",
  "research agent", "Until 2024 the border opened on 1 April by agreement. Since December 2024 it is meant to stay open all year. Left out of the comparison.")
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "reported_openings.csv"), "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["road", "year", "opening_date", "date_basis", "opened_for", "quote", "publisher", "published", "url", "check", "note"])
    for r in ROWS + [KHUNJERAB_NOTE]:
        w.writerow(r)
print(len(ROWS) + 1, "rows")
