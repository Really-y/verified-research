# Bordaz: channels and funnel benchmarks (research notes)

Accessed 2026-12-01. Every figure below is in `channels.findings.json` with a verbatim quote that `fetch_text.py` returned. The channel ideas and fit assessments are my own analysis. They have no source and are labelled as analysis.

## 1. Channel reach by country

All platform numbers come from DataReportal Digital 2026, which compiles ad-tool reach. That makes them tier 4, and they are **not unique active users**. LinkedIn counts *registered members*.

| Platform | AZ | KZ | UZ | TR |
|---|---|---|---|---|
| Internet users (end-2025) | 9.27 million | 19.5 million | 33.1 million (official stat.uz: 94.2% of the population, Jan–Aug 2025) | 77.5 million |
| Instagram | 4.25 million | 13.1 million | 14.1 million | 62.3 million |
| Facebook | 1.65 million | 2.50 million | 2.30 million | 34.7 million |
| LinkedIn (members) | **1.20 million** (was 1.10 million in early 2025; +200 thousand, +20.0%) | 1.90 million | 1.10 million | 21.0 million |
| TikTok 18+ | 7.61 million (overcount) | 16.9 million (overcount) | 2.59 million | 44.9 million |
| YouTube | not published for AZ in the 2026 page | – | – | 57.9 million |
| Telegram | no ad-reach data from any source | WhatsApp leads; Telegram is 2nd | dominant (see below) | not checked |

**LinkedIn in AZ.** LinkedIn has 1.20 million members, which is 15.6% of adults. It is large enough for founder-led outbound to agency and dev-team owners. Membership is not activity, though, so the active share is unknown. Instagram (4.25 million) and TikTok are much bigger in AZ, and Facebook is small (1.65 million).

**Telegram in UZ: yes, dominant.**
- A 2026 national media-consumption study (1,411 adults, reported by Daryo, tier 5) found Telegram channels were the #1 news source (45.7%).
- In the same study, 55% of users spend 30 minutes to 2 hours a day on Telegram.
- A Daryo headline mentions "27mn users" for Wallet in Telegram. Set against 33.1 million internet users, that suggests near-universal use.
- DataReportal's UZ "social media identities" equals the Instagram figure (14.1 million) because Telegram is not measured, so it undercounts.

**Telegram in KZ: not dominant.** WhatsApp is #1.
- Youth of Kazakhstan 2024: WhatsApp 89.4%, Telegram 24.6% (most-used platforms).
- Another youth study (finance.kz): WhatsApp 86,6%, Telegram 70,2%.
- The two Telegram figures disagree and I could not resolve why. Both studies agree that WhatsApp leads.

**Implication (analysis):** Bordaz's Telegram bot is a strong selling point in UZ. In KZ, a WhatsApp notification or integration matters more. In AZ, messenger shares were not verified.

## 2. Funnel benchmarks (global, B2B SaaS, all tier 4)

| Metric | Lenny / OpenView / Pendo, 2023 (1,000+ products) | ChartMogul / Kyle Poyar, Jan 2026 (200 B2B products) | First Page Sage (86 clients, 71% B2B, undated) |
|---|---|---|---|
| Freemium → paid, self-serve | GOOD 3%-5%, GREAT 6%-8% | GOOD 3%-5%, GREAT 8%-12% | 2.6% (organic) / 2.8% (paid) |
| Freemium + sales assist | GOOD 5%-7%, GREAT 10%-15% | – | – |
| Free trial, no card (opt-in) → paid | GOOD 8%-12%, GREAT 15%-25% (all trials) | GOOD 4-6%, GREAT 10%-15% | 18.2% (organic) / 17.4% (paid) |
| Free trial, card required (opt-out) → paid | – | median 30%; GOOD 25%-35%, GREAT 50%-60% | 48.8% (organic) / 51% (paid) |
| Visitor → signup | – | – | freemium 13.3%, opt-in trial 8.5%, opt-out trial 2.5% |
| Median free-to-paid, all models | – | 8% | – |

**Planning maths (analysis, not a sourced fact):** Bordaz is freemium (free for up to 5 users).
- At a 3% free-to-paid rate, 50 paying customers need about 1,670 active free workspaces.
- At 5% (plausible with founder-led sales assist), it is about 1,000.
- At 2.5% (the conservative First Page Sage figure), it is about 2,000.
- At a 13.3% visitor-to-signup rate, that means roughly 7,500–15,000 targeted site visitors.
- A 14-day reverse or opt-in trial of the Team plan at 5–10% would need about 500–1,000 trial starts.

Caveats:
- The Lenny and ChartMogul surveys share an author (Kyle Poyar), so they are only partly independent.
- First Page Sage reports averages from its own clients, which is a selection bias.
- ChartMogul's sample skews toward companies charging $50–249 per customer per month. Bordaz Team costs 49 AZN, about $29 (that conversion is my assumption, not sourced).

## 3. Free and low-cost channels in Azerbaijan

| Channel | Link | Cost | Effort | Why it fits Bordaz's target customers | Verified facts |
|---|---|---|---|---|---|
| KOBİA KOB evləri (SMB Houses), B2B service desks | https://smb.gov.az/en/nav/smb-houses | Free to ask; B2B-partner placement terms unknown | Medium (approach KOBİA as a B2B service provider; banks and insurers already sit there) | Heavy SME foot traffic: 543,033 services in 2025, 4 houses (Baku, Yevlakh, Khachmaz, Shusha) plus a Khudat service centre | yes |
| KOB dostu (SMB Friend) network | https://smb.gov.az (Business services → SMB Friend) | Free | Low–medium (offer free "digitalise your team" workshops to the offices) | 45 offices (2023 figure) that give on-site support to SMEs in the regions | yes (stale) |
| KOBİA sectoral meetings and trainings | https://smb.gov.az/en/all-news | Free | Medium (pitch to speak at food-production, tourism or construction meetings) | 130 meetings with 2,800+ entrepreneurs in 2025, organised by sector, which matches restaurants and construction | yes |
| KOBİA "Startup" certificate | https://smb.gov.az/en/nav/startup-certificate | Free | Low | (a) Bordaz itself may qualify for a 3-year profit-tax exemption. (b) The 282 certified startups (35 in Jan–Jul 2026, mostly Baku) are a prospect list for the dev-team segment. | yes |
| IDDA Incubation Program / hackathons | https://www.tenity.com/program/idda-incubation-program/ ; idda.az | Free (per Tenity FAQ, not verified by script) | High | 4-month programme but **fintech only**, so low fit. Useful for ecosystem visibility only. | partly |
| IDDA × Startup Wise Guys SaaS accelerator | report.az (403, not fetched) | ? | High | Would be a direct fit for a SaaS product | **not verified** |
| AmCham Azerbaijan | https://www.amchamaz.org | Membership has annual fees (amount not checked); M2M Discount Program | Medium | More than 250 members (homepage also says 270+), corporate. Low fit for restaurants and crews; possible fit for agencies and dev teams. | yes |
| ASK (Entrepreneurs Confederation) | https://ask.org.az | Membership (fee not checked) | Medium | More than 70 member associations and unions (2022) give access to sector associations, for example the Construction Materials Producers Association named at the same event | yes (stale) |
| INMerge Innovation Summit (Baku, late Nov) | trend.az coverage | Unknown | Medium | Startup and corporate audience; the 2026 edition was running on 30 Nov – 1 Dec 2026 (seen in Trend headlines; no figures) | headline only |
| INNOLAND incubation centre | innoland.az | Unknown; past Bakcell programme was free | Medium | Co-working and incubation; dev teams | **not verified** |
| Bitrix24 partner network (integrators as resellers or referrers) | https://www.bitrix24.ru/partners/partner/10625370/ | Revenue share (to negotiate) | Medium | Integrators such as INNOVATIV (Gold partner, Baku) already sell task management to Azerbaijani SMEs, and Bordaz has a Bitrix24 importer | 1 partner verified; **AZ partner count not found** (the directory is JS-rendered) |
| Capterra / GetApp / Software Advice, G2, Product Hunt | capterra.com/vendors, sell.g2.com, producthunt.com | Free basic listing (per search summaries only) | Low | Reviews give English-language social proof for TR and KZ expansion | **free terms not verified by script** (pages JS, 403 or 404) |
| Restaurant association | – | – | – | A newly formed "Public Catering and Gastronomy Association (AİİQA)" appears only in a LinkedIn post | **not verified** |
| Coworkings (Coders etc.), university incubators | – | – | – | – | **not searched in depth / not verified** |

## 4. Paid ads reference

- **Meta and Google CPC or CPM for AZ, KZ, UZ or TR: not found** in any verifiable source.
  - Searched: Statista (paywalled), Lebesgue, Superads, Adamigo (no TR or AZ rows returned), Adligator (timed out), and general web search.
  - Global benchmarks exist but were not recorded because they are US-centric.
- **Verified:** from 1 Sept 2026, Meta adds 18% VAT to Facebook ads for advertisers billed in Azerbaijan, unless the advertiser provides a valid TIN (Trend, tier 5). Add this to any budget.
- **Recommendation:** run a 50–100 AZN test in Ads Manager to get real local CPC and CPM.

## Not found, and where I searched

- **Telegram user counts for AZ, KZ, UZ:** searched DataReportal, which has no Telegram ad data; Kursiv (pages returned compressed or binary content); and Statista (paywalled).
- **Official AZ internet and social-media use:** sdg.azstat.gov.az indicator 815 is JS-rendered. The stat.gov.az "Digital development" PDF was not parsed.
- **Current KOB dostu office count (2025/26):** smb.gov.az news only gives the 2023 count of 45.
- **Number of Bitrix24 partners in AZ:** the bitrix24.com directory is JS-rendered.
- **Capterra and G2 free-listing terms:** the official pages returned 404, 403 or a proxy 502.
- **IDDA SaaS accelerator and INNOLAND terms:** report.az returned 403 and idda.az is JS-only.
- **Restaurant and construction association member counts:** nothing official found.

## Verification caveat

The verify script may reject KZ, UZ and TR findings because only the AZ and US country source maps exist (skills/source-map/references/countries/). I could not create `research-data/sources/<ISO2>.md`, because the brief limits me to writing these two files.
