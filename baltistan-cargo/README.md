# Baltistan Cargo

A WhatsApp-first booking tool for a small freight consolidator on the Rawalpindi ⇄ Skardu lane. Static files, no backend, no build step.

It is aimed at small and medium businesses: shops restocking from Rawalpindi, sellers sending stock down-country, and online sellers shipping to Skardu. Customers can give a business name, ask for a business rate on WhatsApp, and the operator board totals each customer's bookings, kg, unpaid freight and cash to send on, per month.

## What is in it

| Page | Who uses it | What it does |
|---|---|---|
| `index.html` | Customers | Shows the price first, then books in four short steps while a bilty-style slip fills in. Sends the booking by WhatsApp or SMS. A half-filled booking is kept on the phone. |
| `ops.html` | You and your handlers | Paste the WhatsApp booking to save it, group bookings into truck loads, track status and payment, see profit per load and per month. |

The WhatsApp message is the booking record. The operator board reads it back, so nothing is retyped.

The customer page has an English/Urdu switch. Share `https://baltistan-cargo.vercel.app/?lang=ur` to open it in Urdu. The WhatsApp message stays in English either way so the board can read it; customers can still type names and goods in Urdu. The operator board is English only.

## Works when the internet doesn't

Gilgit-Baltistan loses mobile data during power cuts and shutdowns (Skardu had 11 days without it in March 2026). So:

- **Offline page.** `sw.js` saves the page, prices and calculator after the first visit. It loads from the network when that answers within 4 seconds, otherwise from the saved copy. It can be added to a phone's home screen (`manifest.webmanifest`).
- **SMS booking.** "No internet? Book by SMS" sends the same booking as one compact line (`BC1|ref|U|kg|total|...`) to the business number. SMS needs only phone signal, so it still works when data is cut, though not during a full network shutdown. When the page is offline, SMS becomes the main button.
- **Offline board.** After one online login, the operator board also opens offline. Paste an SMS booking into the same box as WhatsApp ones.
- **Printed card for people who never opened the site.** `card.html` (linked from the board's Settings) prints on A5 in English and Urdu: a QR code to the site, the SMS number, and a hand-typed format, `BC Skardu 50kg apricots / Ali 0300… / to Sana 0312…`. The board reads that format too, flags it for checking, and reminds you to confirm the price, since none was quoted.

## Rawalpindi address for Skardu shops

`address.html` lets a shop get a Rawalpindi address label to give its suppliers. The shop's code is its own mobile number (`BC-345-4546990`), so codes never clash and need no central list. Set the hub's street address in `config.js` (`hubAddress`); until then the label says the address is shared on WhatsApp. The shop registers by sending a signup message, which the board's **Pindi hub** tab reads. Staff log each parcel that arrives, tell the shop, and **Ship together** turns everything waiting for one shop into a single priced booking.

## Handover code

Each booking has a 4-digit code made from its ref and a secret only the two handlers know (Settings → Handover code secret). The board sends it to the receiver by WhatsApp or SMS, and goods and cash are handed over only when the receiver gives it. Either end can check a code offline, and the manifest never shows it. Both devices must use the same secret; importing a backup copies it.

## Set it up

1. Put your business WhatsApp number in `config.js` (`whatsappNumber`, digits only, e.g. `923001234567`).
   It is set to `923484546990`.
2. Replace the placeholder prices in `config.js` once you have real trucker quotes.
3. Open `ops.html` → Settings and enter what you actually pay: trucker rates, handling, fixed costs.
4. In the Vercel project, set `OPS_USER` and `OPS_PASSWORD` for the operator login.

The shipped numbers are planning assumptions, not market rates: Rs 45/kg up and Rs 23/kg down to customers, against Rs 30 and Rs 15 paid to truckers.

## Run it

Open `index.html` in a browser, or serve the folder:

```bash
npx serve .
```

To deploy, point a Vercel project at this folder. There is nothing to build.

## Tests

```bash
node --test
```

## Limits to know about

- **Operator data stays in one browser.** It is saved in that device's local storage. Use Settings → Export backup often, and send the file to the handler at the other end to import. Two people editing at once will not merge.
- **The operator page has a simple login.** `middleware.js` asks for a username and password on `/ops` and `ops.js`. The credentials are the `OPS_USER` and `OPS_PASSWORD` environment variables in the Vercel project, never in this repo. To change or revoke access, change `OPS_PASSWORD` in Vercel and redeploy. If either variable is missing, the board stays locked.
- **No customer tracking page.** Status updates go out as WhatsApp messages from the board.
- **The quoted price is an estimate.** The board recalculates from the weighed kg.
