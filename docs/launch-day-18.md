# Launch day, 11 July 2027 (18th birthday)

**Recheck all of this in late June 2027.** Rules, forms, fees and amounts change. Everything below was read in search results on 21-22 December 2026; the official pages could not be opened from the build machine. "?" = not confirmed anywhere, look it up first. This is a checklist, not tax or legal advice.

## Have ready before the day
- [ ] Passport or national ID card, valid, name spelled exactly as it will be on the accounts. KDP may ask for a government ID, name and country must match, and publishing waits until it is approved (failed attempts can lock the check for 72 hours).
- [ ] Own bank account that takes EUR/USD transfers: IBAN and BIC/SWIFT.
- [ ] Personnummer. Foreign platforms call it TIN (tax number). KDP's US tax interview (form W-8BEN) accepts a TIN from your own country; a personnummer being accepted is likely but not confirmed (?).
- [ ] PayPal and/or Stripe in own name, for Payhip. Both have their own age and ID rules (?).
- [ ] Skatteverket: ask whether this is hobby (form T2) or business (näringsverksamhet), and whether VAT registration is needed (?). Platforms report sellers' income to the tax office. Save every payout statement from day one.
- [ ] Phone with two-step login, and the postal address where the AdSense PIN letter can arrive.

## Order on the day
1. **AdSense** (first, because its letter takes longest). Own name, own address, tax form. Then link it to YouTube. If an adult's account is linked today, read YouTube's current steps for changing it first (?).
2. **KDP.** One account only (?). Identity check, bank, tax interview, then upload from docs/listings.md: "Why Does That Happen?" first, the three "ready, low expectation" titles after it is live.
3. **Payhip.** Free plan, connect PayPal/Stripe, upload the 5 printables.
4. **Redbubble.** Payment details, then the shirts, a few a day.

## Money: thresholds and delays
| | Smallest payout | When it comes | Cut |
|---|---|---|---|
| AdSense | $100 or the local amount (for SEK probably 700 kr ?) | PIN letter is sent after about $10 (70 kr ?), takes about 3 weeks, must be entered within 4 months. Paid between the 21st and 26th (?) of the month after | already taken by YouTube |
| KDP | none by bank transfer | about 60 days after the end of the month of sale (?) | 60% royalty at $9.99 and up, minus printing |
| Payhip | none | straight to PayPal/Stripe at each sale | 5% on the free plan + card fee |
| Redbubble | $20 / £20 / €20 (one blog says $10 from July 2026 ?) | by the 15th of the month | account fee: 50% of earnings on the Standard plan |

So: nothing sold in July reaches the bank from KDP before about the end of September.

**US tax:** without a finished form Amazon holds back 30% of US royalties. The Sweden-US treaty rate for copyright royalties is listed as 0% (PwC tax summary); claim it in the interview and check that the summary page says 0%.

## Truthful answers about AI
KDP asks at every upload. AI-generated = made by an AI tool, **even if heavily edited afterwards**. AI-assisted (own work polished with AI) needs no answer, but that is not what these books are.
- **Text:** Yes. AI-generated, entire work, extensive editing. Tool: Claude (Anthropic).
- **Images:** Yes. Covers and diagrams are drawn by program code that an AI wrote. If the form has no such choice, still pick AI-generated.
- **Translations:** None.
- Sudoku and word search: the puzzles come from ordinary code, the texts, theme lists and covers from AI. Answer Yes for text and images.
- Payhip: say "made with AI help, checked by hand" in the description only if a person has really checked it by then. Redbubble: read its current AI rule before uploading (?).
- Never write "human-written", "bestselling", "guaranteed" or "only 1% can pass".

## Before pressing publish
- [ ] `python products/build_all.py` ends with 0 failed, and docs/listings.md is unchanged.
- [ ] KDP's own previewer shows no error, and its royalty equals the one in docs/listings.md.
- [ ] Order one author copy of "Why Does That Happen?" and read it on paper before telling anyone about it.
- [ ] The February-March Amazon check (docs/products.md) has been filled in, and its answer followed.
