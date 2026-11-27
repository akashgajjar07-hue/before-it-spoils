# Build the Freshness Clock, Not Another Forecaster

Before It Spoils should take use case **B, perishable inventory optimisation**, as its primary scope, built around lot-level (age-structured) inventory, FEFO issuing, outdating-aware replenishment and a waste–availability frontier. Use case A (hidden demand) should become a supporting real-data layer, not the headline. Project 1 (Retail Floor → Planning Desk) already made "sales are not demand" its headline, cutting simulated demand underestimation from 25% to 6% ([README](https://github.com/akashgajjar07-hue/retail-floor-to-planning-desk/blob/main/README.md)). A "Hidden Demand Engine" headline would therefore repeat it. What is genuinely new is the time dimension: which batch is sold, which batch expires, and whether the next order should be placed at all. FreshRetailNet-50K brings a real ingredient none of the earlier projects had: **hourly stock-status flags for 50,000 store–SKU series of perishables** ([HF card](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K)). It can supply real intraday censoring patterns to a simulated Abu Dhabi network, though only for the parts it actually observes. The dataset holds no inventory quantities, costs, batch ages or waste, so every lot, shelf-life and AED figure in the simulation must be labelled ASSUMED or SIMULATED. The data itself has **not been inspected**, because Hugging Face was blocked from the research sandbox. The employer evidence also argues against an ML-first framing. Across 12 fully read UAE planner and analyst ads, shelf life, expiry, ageing and SLOB appear in 6, safety stock and min/max in 6, and Excel in 6, while FEFO appears in none and SQL in only one. The project must therefore turn sophisticated mechanics into Excel-reproducible, KPI-literate planning outputs. The verdict is **CONDITIONAL GO**. Seven pre-coding conditions apply (Section "Decision register"), chief among them running the data inspection script locally, confirming the in-force UAE date-marking text, and seeking at least two practitioner conversations.

**How to read this report.** Every significant quantity is tagged **REAL** (directly observed in a documented source), **DERIVED** (calculated from identifiable sources), **ASSUMED** (an explicit modelling assumption) or **SIMULATED** (generated for experiments). All worked examples are **HYPOTHETICAL** and computed by hand for this report; they are not results. Nothing here reports a result from FreshRetailNet-50K data, because none was observed. Section 35 is an **AI-generated** critical review and is not professional validation. Verification tags from the underlying research, such as [DOC], [CODE], [V], [V-partial], [R], [UNVERIFIED] and "title only", are kept in the text and in the source register (Section 37).

---

## 1. Executive summary: a time-structured inventory problem beats a demand-correction rerun

The central research question in the brief is sound but too broad. This report recommends narrowing it to one question: **how should a fresh-food planner decide what to order, which lots to issue and when to intervene, when every unit carries its own clock, and what does each policy cost in waste, availability and margin?** That question uses the operational knowledge an Abu Dhabi employer will test. It is reproducible on a laptop. Unlike Projects 1–3, it needs a different event structure: lots that age, expire and must be conserved one by one.

The evidence supports five headline judgements.

**First, retail is a small share of food-waste tonnage but a large share of controllable margin.** UNEP's Food Waste Index 2024 puts retail at **131 Mt of the 1.05 bn t** wasted at consumer-facing levels in 2022, with households at 631 Mt ([UNEP key messages](https://wedocs.unep.org/bitstream/handle/20.500.11822/45275/Food-Waste-Index-2024-key-messages.pdf?sequence=4)). A store-level project should argue from shrink, markdown and lost sales, not from global tonnage.

**Second, the UAE context is real but thinly quantified.** The UAE aims to cut food loss and waste by 50% by 2030 ([Gulf News, 25 Oct 2026](https://gulfnews.com/uae/environment/uae-plans-up-to-five-alternative-food-supply-sources-to-safeguard-against-disruptions-1.500722859)). ne'ma's national baseline results, due in H1 2026, were **not found** ([The National, 7 May 2025](https://www.thenationalnews.com/news/uae/2025/05/07/uae-to-track-household-food-waste-under-nationwide-study)). The headline UAE waste-cost figures conflict with each other.

**Third, FreshRetailNet-50K is the right real-data anchor for intraday censoring, and the wrong source for anything else.** It offers hourly stockout flags, weather, discount flags and a published benchmark. Sales are **globally normalised**, and there are no price, cost, inventory, batch or waste fields ([HF card](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K)).

**Fourth, the literature hands Akash a credible, non-straw-man baseline set.** The baseline is a periodic-review order-up-to policy with FEFO. The challengers are an outdating-aware variant in the style of Broekmeulen & van Donselaar (2009) and a stock-level-capped hybrid in the style of Haijema & Minner (2016) ([EconBiz](https://www.econbiz.de/Record/a-heuristic-to-manage-perishable-inventory-with-batch-ordering-positive-lead-times-and-time-varying-demand-broekmeulen-rob/10003904595); [IDEAS](https://ideas.repec.org/a/eee/proeco/v181y2016ipap215-225.html)). Reinforcement learning is not justified at this scale.

**Fifth, the UAE date-marking regime is stricter than Codex, and that shapes the product.** The draft UAE.S FDS 150-1/2016 bars sale or display after a **best-before** date as well as after expiry, and sets maximum shelf lives for categories such as chicken (3 days) and pasteurised milk (5 days) ([WTO TBT notification](https://members.wto.org/crnattachments/2016/TBT/ARE/16_3066_00_x.pdf)). The in-force text is paywalled, so this must be verified before coding.

The recommended signature interaction is **the Freshness Clock**: a lot timeline in which batches visibly age, are consumed under FEFO, and either sell out or expire. It is paired with **the Waste–Availability Frontier**, which compares policies at matched service levels. The highest-ranked deliverable after the web application is an **Excel perishable planning workbook**, because the job-ad evidence rewards it far more than machine learning.

### Corrections to the brief

The research found six factual points in the brief that need correcting before any public material is written.

| Brief assumption | Finding | Source |
|---|---|---|
| Emirates Food Industries is an Agthia entity | EFI is "a member of the National Holding Group"; AD Ports signed it a 50-year Khalifa Port lease on 28 Jul 2025 (ANNOUNCED) | [AD Ports](https://www.adportsgroup.com/en/news-and-media/2025/07/28/ad-ports-group-signs-land-lease-agreement-at-khalifa-port-with-emirates-food-industries-group) |
| Abu Dhabi Food Hub as a current employer | Under construction; targeting "operational readiness by Q4 2026"; operating status as of Nov 2026 unverified | [AD Ports, 20 May 2026](https://www.adportsgroup.com/en/news-and-media/2026/05/20/axione-development-to-build-advanced-cold-chain-infrastructure-at-abu-dhabi-food-hub) |
| Carrefour UAE's operating entity uncertain | Majid Al Futtaim still operates Carrefour in the UAE; "no plan" to rebrand (18 Sep 2025); franchise renewed Apr 2025 | [The National](https://www.thenationalnews.com/business/2025/09/18/no-immediate-plans-to-close-uaes-carrefour-stores-operator-says) |
| LuLu planning systems unknown | LuLu selected RELEX on 22 Apr 2025 for forecasting and replenishment across 250+ stores and 10 DCs (ANNOUNCED; go-live unknown) | [RELEX](https://www.relexsolutions.com/news/lulu-retail-holdings-to-boost-supply-chain-efficiency-with-relex/) |
| Nahmias (1994) as the Kaplan–Meier censored-demand reference | Nahmias (1994) is a normal-theory MLE/BLUE estimator paper; the KM inventory reference is Huh et al. (2011) | [IDEAS Nahmias](https://ideas.repec.org/a/wly/navres/v41y1994i6p739-757.html); [IDEAS Huh](https://ideas.repec.org/a/inm/oropre/v59y2011i4p929-941.html) |
| Sanders's dynamic-pricing evidence as Wasteless data | Sanders used Pick 'n Save artisanal bread data (97 stores) | [UC San Diego Today](https://today.ucsd.edu/story/dynamic-pricing-could-cut-greenhouse-gas-emissions-from-landfills-far-more-than-organic-waste-bans) |

---

## 2. Recommended primary use case: B wins because A is already spent

The four candidate scopes were scored against the brief's ten criteria. The scores below are **the author's judgement** on a 1–5 scale (5 = strongest). They rest on the evidence in Sections 5, 6, 9 and 24.

| Criterion | A. Hidden demand | B. Perishable inventory | C. Markdown / waste | D. UAE distribution resilience |
|---|---|---|---|---|
| Employer relevance (job-ad tally) | 3 (forecasting appears in 8/12 ads, but censoring is never named) | **5** (inventory 12/12; ageing/expiry/SLOB 6/12; safety stock 6/12) | 2 (promotions/markdown 2/12) | 2 (GCC context 1/12; transport is Project 4's territory) |
| Data accessibility | **5** (FRN hourly stock flags) | 3 (simulation, informed by FRN shapes) | 1 (no causal price data) | 2 (aggregated trade data, 2010–2017) |
| Operational realism | 4 | **5** | 3 | 3 |
| Research depth | 4 | **5** (age-structured theory, EWA, lost sales) | 4 | 3 |
| Analytical credibility | 3 (true lost demand is unobservable) | **4** | 2 (elasticity must be assumed) | 2 |
| Differentiation from Projects 1–3 | **1** (Project 1 headline) | **5** (lot-level ageing, FEFO new) | 2 (Project 1 markdown ladders) | 3 (overlaps Project 4) |
| Originality as portfolio piece | 2 | 4 | 3 | 3 |
| Development complexity (5 = manageable) | 4 | 3 | 4 | 2 |
| Visual storytelling | 3 | **5** (batches ageing on a timeline) | 3 | 3 |
| Personal learning value | 3 | **5** | 3 | 3 |
| **Total / 50** | 32 | **44** | 27 | 26 |

**Recommendation:** B is the primary use case. Three complementary capabilities sit beside it.

**(i) A real-data "Stockout Hours" layer from FreshRetailNet-50K.** This is genuinely different from Project 1. Project 1 corrected daily censoring in synthetic data by averaging in-stock days. Here the hourly flags let the project estimate *when* a shelf emptied, and the literature shows timing carries most of the information. Jain, Rudi & Wang (2015) found that recording stockout timing removes **76.1%** of the expected-profit loss caused by observing stockouts only ([IDEAS](https://ideas.repec.org/a/inm/oropre/v63y2015i1p134-150.html)).

**(ii) A single, tightly bounded last-days markdown decision** under labelled HYPOTHETICAL elasticity bands.

**(iii) Receipt-side stress tests** for short remaining shelf life and variable lead time. This is the only part of D that belongs here.

Inventory redistribution between stores is deferred. Project 1 already shows transfers ([README](https://github.com/akashgajjar07-hue/retail-floor-to-planning-desk/blob/main/README.md)), and perishable transshipment literature was not verified this session.

**Revised central research question:** *When every unit of fresh stock carries its own expiry clock, which replenishment, issuing and last-day intervention policies give the best balance of availability, avoidable waste and gross margin, and how much does the answer depend on what we cannot observe (true demand during stockouts, remaining life at receipt, and customer picking behaviour)?*

The steelman for A deserves a hearing. FRN's latent-demand benchmark is a ready-made, citable research problem, and reproducing it would show rigour. It still fails as a headline for three reasons. A recruiter will see "demand correction" twice in the portfolio. The benchmark's ground truth is itself simulated masking ([arXiv](https://arxiv.org/html/2505.16319v1)). And the job ads do not screen for it. A survives as an input whose value is measured *through* inventory outcomes, which is also the methodologically correct framing ([Kourentzes et al. 2020](https://ideas.repec.org/a/eee/proeco/v225y2020ics0925527319304323.html)).

---

## 3. Global food supply chain research: fresh produce loses most before retail, and stockouts are mostly self-inflicted

Fresh produce is the weakest link in the pre-retail chain. FAO's SDG portal (metadata dated 1 Oct 2026) reports global food loss at **13.3% in 2023**, against 13.0% in the 2015 baseline. **Fruits and vegetables rose from 23.2% to 25.4%**, the highest of any commodity group and the only one that worsened noticeably. FAO attributes the overall rise mainly to data revisions ([FAO SDG portal](https://www.fao.org/sustainable-development-goals-data-portal/data/indicators/1231-global-food-losses)). Cold chain is a structural driver. UNEP and FAO's 2022 cold-chain report links the lack of effective refrigeration to the loss of **526 Mt of food, 12% of global production**, and to roughly 1 Gt CO2e in 2017 ([UNEP press release, 12 Nov 2022](https://www.unep.org/news-and-stories/press-release/amid-food-and-climate-crises-investing-sustainable-food-cold-chains)).

Price volatility raises the cost of each spoiled unit. The FAO Food Price Index stood at **133.9 points in October 2026**, 5.9% above a year earlier and 16.4% below the March 2022 peak. That figure comes via a Reuters-style secondary report, and the November index was not yet released at research date ([bdnews24](https://bdnews24.com/world/jd567gkbte)).

The most useful global finding for this project is old but canonical. Gruen, Corsten and Bharadwaj's 2002 compilation covered 52 studies, 661 outlets and 29 countries. It found a **worldwide average out-of-stock rate of 8.3%**. About **47% of out-of-stocks came from store ordering and forecasting** and 70–75% originated at retail. In response, 31% of shoppers went to another store and 9% bought nothing ([FMI news release, 14 Oct 2002](https://fmi.org/newsroom/news-archive/view/2002/10/14/new-industry-study-explores-root-causes-of-global-out-of-stock-dilemma)). The study did not report perishables separately. Its significance is that stockouts are largely a replenishment-logic problem, which is exactly what a planner controls.

Overstocking carries the opposite risk: spoilage and markdowns. That two-sided trade-off is the analytical core of Before It Spoils.

**Gaps.** This session retrieved no authoritative statistics on climate disruption, import dependency at global level, or traceability. No newer perishable-specific out-of-stock rate was verified. The report therefore does not quantify those themes, and the project should not either.

---

## 4. Food loss and waste research: three numbers that must never be added together

Food loss and food waste are measured by different custodians, over different supply-chain stages and against different denominators. The table fixes the definitions the project should use.

| Metric | Custodian / indicator | Stages covered | Latest figure | Measurement year | Published | Key limitation |
|---|---|---|---|---|---|---|
| Food loss % | FAO, SDG 12.3.1a | Production up to **but excluding** retail (harvest, storage, transport, primary processing, wholesale) | 13.3% (F&V 25.4%) — REAL | 2023 | Portal metadata 1 Oct 2026 | Modelled; changes driven partly by data revisions ([FAO](https://www.fao.org/sustainable-development-goals-data-portal/data/indicators/1231-global-food-losses)) |
| Food waste | UNEP, SDG 12.3.1b (FWI 2024, with WRAP) | Retail, food service, households | 1.05 bn t; 19% of food available to consumers — REAL | 2022 | 27 Mar 2024 | Only 4 G20 countries plus the EU have tracking-quality data; retail coverage "remains poor" ([UNEP](https://wedocs.unep.org/bitstream/handle/20.500.11822/45275/Food-Waste-Index-2024-key-messages.pdf?sequence=4)) |
| Retail food waste | UNEP FWI 2024 | Retail only | 131 Mt (≈12% of consumer-level waste — DERIVED) | 2022 | 27 Mar 2024 | Extrapolated from few countries; believed to include inedible parts [UNVERIFIED THIS SESSION] |
| EU retail & distribution | Eurostat via secondary reporting | Retail and distribution | ≈10 kg/inhabitant of ≈129 kg (≈8% — DERIVED) | 2023 | Secondary report | Eurostat primary page not opened ([Trade Magazin](https://trademagazin.hu/en/eurostat-az-eu-ban-lakosonkent-kozel-130-kilogramm-elelmiszer-veszett-karba-2023-ban)) |
| UK retail | WRAP Courtauld 2025 progress | Retail | ≈0.28 Mt (+6%) vs ≈1.5 Mt supplier waste | 2015–18 | Undated article | Old data ([The Grocer](https://www.thegrocer.co.uk/food-waste/uk-retail-food-waste-increases-despite-overall-levels-dropping/601388.article)) |
| US surplus | ReFED 2026 | Farm to fork, "surplus" includes donated and animal feed | 70 M tons, ≈29% of supply | 2024 | 7 Apr 2026 | Surplus ≠ waste ([ReFED](https://refed.org/food-waste/refed-us-food-waste-report-2026/)) |

FAO's 13% loss and UNEP's 19% waste use different denominators, so they **must not be summed to "32%"**. The older "one third of food is lost or wasted" figure (FAO 2011) is superseded and not comparable. The jump from 931 Mt (FWI 2021, data year 2019) to 1.05 bn t (FWI 2024) reflects changed methodology, **not growth** ([Asharq Al-Awsat](https://english.aawsat.com/node/2841041)). Household waste (631 Mt; 79 kg/capita) is driven by consumer behaviour. Using it as evidence of retailer inventory waste is a category error.

Recommended wording for the project: *"FAO estimates 13% of food is lost between harvest and retail (2023); UNEP estimates a further 19% of food available to consumers is wasted at retail, food service and household level (2022), of which retail is roughly 12%."*

Two further claims need care. The "8–10% of global GHG" figure covers loss **and** waste combined ([UNEP](https://wedocs.unep.org/bitstream/handle/20.500.11822/45275/Food-Waste-Index-2024-key-messages.pdf?sequence=4)). Its IPCC origin is [UNVERIFIED THIS SESSION], and it cannot be attributed to retail or converted from tonnes with a single factor. Peer-reviewed fresh-category shrink rates were also **not verified**, so commonly quoted figures (such as produce shrink of 10% or more) must not appear in the project.

**Implication for the project:** omit carbon conversion from the core scope. Report waste in units and AED at cost, with an explicit rationale for the deferral (Section 21).

---

## 5. Abu Dhabi and UAE industry research: the policy target is clear, the measurement is not

**Import dependency.** The "UAE imports about 90% of its food" figure is ubiquitous, but the research found no primary source giving the year and the basis (calories, value or volume). The Atlantic Council attributes it loosely to the FAO country profile ([Atlantic Council, 22 Aug 2024](https://www.atlanticcouncil.org/blogs/menasource/uae-food-security)). Present it as "widely reported to import roughly 85–90% (commonly attributed to FAO)". The same article reports that about 70% of UAE food imports transit the Bab el-Mandeb Strait, also without a primary source.

**Policy.** The National Food Security Strategy 2051 targets first place in the Global Food Security Index. It sets out 38 initiatives, an 18-category national food basket, and **3–5 alternative supply sources per major food category** ([u.ae NFSS 2051](https://u.ae/en/about-the-uae/strategies-initiatives-and-awards/strategies-plans-and-visions/environment-and-energy/national-food-security-strategy-2051)). Its launch date is reported as November 2018 by Gulf News and as 2019 by the Atlantic Council, which conflict. The UAE's last confirmed GFSI ranking is 23rd of 113 (2022) ([u.ae GFSI](https://u.ae/en/information-and-services/environment-and-energy/food-security/global-food-security-index)). The national loss-and-waste target is a **50% cut by 2030**, aligned with SDG 12.3 ([ACCA AB Magazine, Jan 2026](https://abmagazine.accaglobal.com/global/articles/2026/jan/business/uae-gets-serious-about-food-waste.html)).

**ne'ma.** ne'ma was established in March 2022 and is administered by the Emirates Foundation. Its first National Food Loss and Waste Baseline Study involves 3,000 participants across seven emirates, with partners including MOCCAE, ADAFSA, Tadweer and FCSC. Results were promised for H1 2026 but were **not found** ([The National, 7 May 2025](https://www.thenationalnews.com/news/uae/2025/05/07/uae-to-track-household-food-waste-under-nationwide-study)). The pre-baseline figures conflict. ne'ma cites **AED 6 bn** (≈US$1.63 bn) a year and "nearly 40%" wasted. MOCCAE cites **3.27 Mt to landfill costing US$3.5 bn** ([ACCA](https://abmagazine.accaglobal.com/global/articles/2026/jan/business/uae-gets-serious-about-food-waste.html)). Households account for 61% of UAE food waste per ne'ma's 2022 survey ([The National, 5 Mar 2025](https://thenationalnews.com/climate/2025/03/05/ramadan-food-waste)). The project must therefore not claim to address "the 40%". Its contribution is store- and DC-level avoidable waste.

**Organisations and facility status.** The table records what was verified and what was not.

| Organisation | Status | What was verified | Relevance |
|---|---|---|---|
| LuLu Retail (HQ Abu Dhabi, ADGM) | OPERATING | 240 stores at 31 Aug 2024 (103 UAE) ([Zawya](https://zawya.com/en/press-release/companies-news/lulu-retail-holdings-plc-announces-its-intention-to-float-on-the-abu-dhabi-securities-exchange-amxfe8cz)); RELEX selected Apr 2025, fresh not mentioned ([RELEX](https://www.relexsolutions.com/news/lulu-retail-holdings-to-boost-supply-chain-efficiency-with-relex/)) | Strongest Abu Dhabi signal of investment in automated replenishment |
| Majid Al Futtaim / Carrefour UAE | OPERATING | Exited Carrefour brand in Jordan, Oman, Bahrain, Kuwait (HyperMax); UAE retained ([Gulf News](https://gulfnews.com/business/retail/carrefour-rebrands-to-hypermax-across-gulf-markets-but-what-about-the-uae-1.500275392)); RELEX on-shelf inventory partnership 2021 ([RELEX](https://www.relexsolutions.com/news/majid-al-futtaim-partners-with-relex-to-tailor-on-shelf-inventory-across-carrefour-stores/)) | Dubai-centred, hires UAE-wide |
| Agthia Group | OPERATING | FY2025 revenue AED 4.8 bn; digital moved to "scaled enterprise platforms" incl. AI ([Agthia](https://agthia.com/en/media-hub/agthia-delivers-resilient-fy-2025-performance-builds-momentum-stepping-2026)); Supply Planner ad in Al Ain (Section 6) | Clearest Abu Dhabi food employer posting shelf-life planner content; Al Ain Farms relationship and SAP **not confirmed** |
| Silal (ADQ) | OPERATING | KEZAD DC: 41,000 m², 36,800+ pallet positions, cold storage (Jun 2024) ([AD Media Office](https://www.mediaoffice.abudhabi/en/environment/silal-inaugurates-one-of-uaes-largest-food-distribution-facilities-at-kezad/)); 850+ contract farms in 2021, may be outdated ([Gulf News 2021](https://gulfnews.com/business/markets/agri-tech-firm-silal-to-source-30000t-of-fresh-produce-from-850-abu-dhabi-farms-1.1617613965722)) | Local produce aggregation, packhouse, DC — direct fit for fresh planning |
| Abu Dhabi Food Hub (AD Ports + Ghassan Aboud, with Rungis) | ANNOUNCED / under construction | Wholesale hub at KEZAD; Axione cold-chain plot signed 20 May 2026; Q4 2026 readiness target ([KEZAD](https://stg.kezadgroup.com/en/sectors-overview/food/abu-dhabi-food-hub); [AD Ports](https://www.adportsgroup.com/en/news-and-media/2026/05/20/axione-development-to-build-advanced-cold-chain-infrastructure-at-abu-dhabi-food-hub)) | Future employer; not hiring evidence |
| Emirates Food Industries (National Holding) | ANNOUNCED | Khalifa Port grain silos ≈150,000 t ([AD Ports](https://www.adportsgroup.com/en/news-and-media/2025/07/28/ad-ports-group-signs-land-lease-agreement-at-khalifa-port-with-emirates-food-industries-group)) | Grain, not fresh — low relevance |
| AD Ports / KLP21 | PLANNED 2022; status UNVERIFIED | Multi-temperature chambers −26°C to +25°C ([Gulf Business](https://gulfbusiness.com/klp21-a-global-benchmark-for-food-and-healthcare-logistics/)) | Cold-chain logistics roles |
| Al Dahra | OPERATING | Overseas farmland and commodities ([Atlantic Council](https://www.atlanticcouncil.org/blogs/menasource/uae-food-security)) | Commodities, low fresh-planning relevance |
| Kibsons (Dubai) | OPERATING | Reports ≈1–2% wastage; first AI initiative is demand forecasting ([ACCA](https://abmagazine.accaglobal.com/global/articles/2026/jan/business/uae-gets-serious-about-food-waste.html)) | Online fresh grocer; self-reported figure |
| ADAFSA | Regulator | Inspects food imported, produced or sold in Abu Dhabi; partner in both baselines ([Gulf News 2022](https://gulfnews.com/amp/story/uae%2Fabu-dhabi-to-reduce-food-waste-by-developing-new-baseline-1.92600025)) | Sets the boundaries in Section 23 |

**Seasonality.** Credible quantitative UAE grocery evidence for Ramadan, Eid, summer or tourism effects is **absent**. The widely quoted "33% Ramadan waste spike" comes from a 2018 article quoting an unnamed official, with no methodology ([Gulf News, 2018](https://gulfnews.com/uae/government/33-per-cent-spike-in-food-waste-daily-in-uae-during-ramadan-1.1854899)). Seasonal effects must therefore be **ASSUMED scenario parameters** with sensitivity ranges. Because Ramadan moves through the Gregorian calendar, they should be modelled as event features rather than fixed weeks.

**Why this matters for Akash's career.** The decisions UAE fresh planners make are partly evidenced (LuLu's network replenishment, Silal's contract sourcing, national multi-sourcing policy) and partly inferred: daily order quantities, safety stock against shelf life, markdown timing and allocation of constrained imports. A project that frames Abu Dhabi as an *illustrative* KEZAD-DC-to-store network, explicitly labelled fictional, speaks to LuLu, Silal, Agthia and quick-commerce employers without implying validation by any of them.

---

## 6. Employer and job-market analysis: shelf life and safety stock outrank machine learning

The research fully read 15 UAE ads, partially read 4, and logged about 8 snippet-only leads. Most ads had already closed when fetched, which is normal for job boards. Bayt, Naukrigulf and LinkedIn were largely unreachable, so **LuLu, MAF/Carrefour and Silal ads are missing from the sample**. Food-retail requirements are therefore probably under-represented. The 12 core planner/analyst ads are listed below; "realistic" means open to an expatriate with 0–3 years' experience.

| # | Employer / role | Location | Date | Experience | Technical requirements | Notable business content | Realistic? | Source |
|---|---|---|---|---|---|---|---|---|
| 1 | Agthia — Supply Planner (unit "AAFB-Al Ain") | Al Ain | 15 Jul 2026 | 2–3 yrs | MRP, "statistical modeling and planning tools" | MRP with "lead times, MOQs, shelf life"; min/max/safety stock; "stock aging, expiry exposure, and batch management"; SLOB | Borderline | [Agthia careers](https://careers.agthia.com/job/Supply-Planner/1415098633/) |
| 2 | Etihad — Inventory Analyst | Abu Dhabi | Not shown | 3 yrs | Advanced Power BI & Excel; SQL/Oracle; Python an advantage | KPIs, dashboards, business cases | Borderline | [GulfTalent](https://www.gulftalent.com/uae/jobs/inventory-analyst-650103) |
| 3 | Unilever — NFS Demand Planning Asst Manager | Dubai | 25 Jan 2026 | 3+ yrs | Kinaxis, advanced Excel; ML forecasting preferred | S&OP/S&OE, distributor SLOB | No | [Unilever](https://careers.unilever.com/en/job/dubai/nutrition-and-food-solutions-demand-planning-assistant-manager/34155/91019135120) |
| 4 | Unnamed FMCG/grocery — Associate Demand Planner | Dubai (stock in KD) | 9 Feb 2026 | FMCG replenishment "a must" | Excel, Tableau, Looker, SAP APO/ERP | "fresh product replenishment"; "near-expiry risk"; availability, lost sales, stock cover | Yes by title, but prior FMCG experience required | [GulfTalent](https://www.gulftalent.com/mobile/uae/jobs/associate-demand-planner-558559) |
| 5 | talabat — Associate Inventory Controller | Dubai | Expired | 4+ yrs | — | Shrinkage % against sales; turnover | No | [Delivery Hero](https://careers.deliveryhero.com/job/associate-inventory-controller-in-dubai-uae-jid-8393) |
| 6 | talabat — Specialist Demand Planning | Dubai | Expired | 4+ yrs | — | Lead times, reorder points, order quantities; "No OOS or OVS" | No | [Delivery Hero](https://careers.deliveryhero.com/job/specialist-demand-planning-in-dubai-uae-jid-10197) |
| 7 | Unnamed client via AW Connect — Supply Data Analyst | Dubai | 29 Jun 2026 | 1–3 yrs | ERP essential; SAP/Anaplan; Power BI | Fill rate, OTD, stock coverage; shortage/overstock flags | **Yes — best fit** | [Talentmate](https://www.talentmate.com/jobs/uae/dubai/supply-data-analyst/2606-7961-45) |
| 8 | Ounass — UAE National Assistant Planner | Dubai | Not shown | 0–2 yrs | Excel/Sheets | Sell-through, cover, ageing | No (UAE nationals) | [Ounass](https://careers.ounass.com/jobs/7723437-uae-national-assistant-planner) |
| 9 | Al-Futtaim — Allocation Analyst (temp) | Dubai | 30 Apr 2026 | 2–4 yrs | Excel; Oracle, SAP, JDA | Allocation, min/max, store clusters | **Yes** — matches UK fashion retail | [Talentmate](https://www.talentmate.com/jobs/uae/dubai/allocation-analyst-retail-clothing-and-accessories-uae/2604-4881-1070) |
| 10 | Chalhoub — Merchandise Planner | Dubai | 29 Jul 2026 | 7 yrs | — | OTB, markdown of aging stock; asks candidates not to use GenAI in assessments | No | [Chalhoub](https://careers.chalhoubgroup.com/jobs/8140687-merchandise-planner-fashion) |
| 11 | Al-Futtaim (ACE) — Demand & Supply Planner | Dubai | Not shown | 3+ yrs, Master's preferred | SAP advanced; JDA | GCC supply plans; S&OP; aged stock | Borderline | [GulfTalent](https://www.gulftalent.com/uae/jobs/demand-supply-planner-retail-657358) |
| 12 | Al-Futtaim — Head of Planning, Food (M&S UAE) | Dubai | 10 Jul 2026 | 10+ yrs | **RELEX**, SAP, Power BI/Excel | "maximizes availability while optimizing inventory investment and **waste**" | No (evidence of practice) | [Talentmate](https://www.talentmate.com/jobs/uae/dubai/head-of-planning-food-retail-mands-uae/2607-1825-1605) |

**Recurring requirements (counts out of 12, from the researcher's reading of fetched text, not a mechanical keyword count).**

| Requirement | Count | Requirement | Count |
|---|---|---|---|
| Inventory management / monitoring | 12 | BI tool (Power BI 3, Tableau/Looker 1) | 4 |
| Stakeholder communication | ~10 | Commercial / working capital | 4 |
| Forecasting (any) | 8 | S&OP | 3 |
| SAP / ERP / Oracle | 7 | Category management | 3 |
| Replenishment / PO execution | 7 | Explicit expiry / shelf life | 2 |
| Service-level KPIs (fill rate, OOS, OTIF) | 7 | Waste / shrink | 2 |
| Excel | 6 | Promotions / markdown | 2 |
| Ageing / SLOB / near-expiry | 6 | SQL | 1 |
| Advanced planning system (Kinaxis, RELEX, Anaplan, JDA, APO) | 6 | Python (advantage) / ML (preferred) | 2 |
| Safety stock / min-max / reorder parameters | 6 | Explicit "fresh" | 1 |
| Supplier management | 5 | **FEFO named** | **0** |

Two structural constraints matter as much as skills. First, the genuinely entry-level (0–2 years) ads found were **UAE-national-only** (Ounass; Wood's Graduate Supply Chain, "Family Book required" — [Bayt](https://gamma.bayt.com/en/uae/jobs/graduate-supply-chain-uae-national-74402991/)). Emiratisation rules require firms with 50+ staff to grow Emirati skilled headcount by 2% a year ([MoHRE](https://mohre.gov.ae/en/guidance-and-awareness-portal-new/emiratisation-targets)), paced at +1% per half-year in 2026 with financial contributions from 1 Jul 2026 ([Gulf Today](https://www.gulftoday.ae/news/2026/05/07/june-30-is-the-final-deadline-for-private-sector-to-achieve-emiratisation-targets-for-first-half-of-2026)). Second, only about 3 of the 12 core ads are realistic for Akash now. The realistic route is a 1–3-year analyst, allocation or replenishment role, where UK store replenishment experience counts. Arabic is never required in the sample, and no ad demands UAE experience.

Salary evidence is low quality. Michael Page's 2027 guide lists planners at AED 20,000 / 25,000 / 35,000. The fetched text called this annual, but it is almost certainly monthly and needs a manual check ([Michael Page](https://www.michaelpage.ae/salary-guide/uae/procurement-and-supply-chain/supply-chain-demand-supply-inventory-planner)). PayScale's early-career median of AED 90,000 a year rests on **7 profiles from 2023** ([PayScale](https://www.payscale.com/research/AE/Job=Supply_Chain_Planner/Salary/08a42fba/Early-Career-Supply-Chain)). An indicative early-career range of roughly AED 7.5k–15k a month is a DERIVED triangulation, not a fact.

### Job-requirement-to-project-feature matrix

| Requirement (count/12) | Project feature that evidences it | Deliverable | Priority |
|---|---|---|---|
| Inventory monitoring (12) + service KPIs (7) | Fill rate, availability, stock cover, waste rate per SKU-store; matched-service comparisons | Web app KPI strip; Excel KPI sheet | Essential |
| Safety stock / min-max / reorder (6) | (R,S) with critical-ratio service targets; outdating-aware order-up-to; worked examples | Excel workbook with live formulas | Essential |
| Ageing / SLOB / expiry (6) + explicit shelf life (2) | Lot-level ageing; remaining-life buckets (0–1, 2–3, 4–7, 8+ days); expiry exposure report | SQL ageing query + Excel/BI ageing report | Essential |
| Excel (6) | Hand-reproducible FEFO/FIFO, newsvendor, markdown examples | Excel workbook | Essential |
| ERP/SAP/APS (7/6) | Data model mapped to SAP-style objects (material, batch, plant, storage location, goods receipt); note on RELEX concepts mirrored | Data dictionary + mapping note | Essential (cheap) |
| Forecasting (8) | One transparent distributional forecast on stockout-adjusted demand; evaluated by decision outcomes | Notebook + methodology | Supporting |
| Replenishment / PO (7) | Daily order proposals with case packs and MOQs; "The Order That Should Not Be Placed" explanation | Freshness Clock | Essential |
| Stakeholder communication (~10) | One-page planning brief per scenario; 3-minute walkthrough | Executive deck; brief template | Essential |
| BI tool (4) | One ageing / waste-availability report page | Power BI or Excel pivot dashboard | Optional (see Section 32) |
| Commercial (4) | Accounting identity; gross margin after waste; working capital at cost | Excel P&L sheet | Essential |
| Waste / shrink (2) + markdown (2) | Waste anatomy (model-defined); last-days markdown under elasticity bands | Web app module | Optional-core |
| SQL (1) | DuckDB queries for ageing, SLOB, stockout hours | SQL folder | Supporting (already shown in Projects 1–2) |
| Python / ML (2) | Simulation engine; no ML headline | Repo | Supporting |

**Rejected as low employability value:** deep RL ordering, LLM chat interfaces, transformer-based demand recovery re-implementations, carbon dashboards, and a multi-echelon network optimiser.

---

## 7. Operational workflows: the fresh chain from field to bin, and who decides what

The chain from origin to final sale has the following stages. Responsibilities follow standard industry practice except where a citation is given. UAE-specific role descriptions were not retrieved, so the role mapping is **[Inference]**.

**Production and harvest.** Farmers and producers grow and harvest, then grade, pack and sometimes pre-cool. In Abu Dhabi, Silal's contract-farming model supplies inputs and agronomy to farmers, then quality-checks and distributes produce ([Gulf News 2021](https://gulfnews.com/business/markets/agri-tech-firm-silal-to-source-30000t-of-fresh-produce-from-850-abu-dhabi-farms-1.1617613965722)). Pre-retail losses (FAO 12.3.1a) occur here, through storage, transport and wholesale.

**Procurement and importation.** Procurement planners and importers choose origin, supplier, volume and mode (air or sea). National policy pushes towards 3–5 alternative sources per category ([u.ae](https://u.ae/en/about-the-uae/strategies-initiatives-and-awards/strategies-plans-and-visions/environment-and-energy/national-food-security-strategy-2051)). Lead time and **remaining shelf life at receipt** are set at this point. They are the two receipt-side variables Before It Spoils treats as uncertain inputs.

**Temperature-controlled transport and DC receiving.** Logistics providers move product. DC operators receive it, check temperature and documentation, and record lot codes. The Dubai Food Code, a comparator rather than Abu Dhabi law, requires enough time to remain before expiry at receipt and documented returns of unacceptable food ([DM Food Code](https://dmpmedia.dm.gov.ae/uploads/2024/10/Food-Code-2013-English.pdf)). Food-quality personnel accept, reject or hold stock.

**Storage, allocation and store replenishment.** Inventory and replenishment planners set order quantities, safety stock and allocation across stores. Store operations fill shelves, rotate stock and apply markdowns. Rotation in the backroom can be FEFO, but **customers on a self-service shelf often pick the freshest unit** (LIFO-like behaviour), which van Donselaar et al. (2006) discuss ([TU/e](https://research.tue.nl/en/publications/inventory-control-of-perishables-in-supermarkets/)).

**Sale, markdown, redistribution and waste.** Category managers set pricing rules. Store teams execute reductions. Within-date surplus may go to licensed partners after human review (Section 23). Expired, recalled or excursion-affected stock is held and disposed of, and the disposal is recorded. Demand planners consume sales history that is censored whenever shelves were empty. Regulators (ADAFSA in Abu Dhabi) inspect and can trace, recall and withdraw ([FAOLEX Reg. 3/2008](https://leap.unep.org/en/countries/ae/national-legislation/regulation-no3-2008-food-traceability-and-recall)).

**Three distinctions the app must preserve.** *Freshness* is a commercial-quality concept: how attractive and how long-lasting a unit is. *Remaining shelf life* is a time quantity, either printed or estimated. *Safety eligibility* is a regulatory and QA determination. A unit can look fresh and still be ineligible, for example after a recorded temperature excursion. Appearance is never evidence of safety.

---

## 8. Professional terminology glossary

| Term | Plain-English meaning |
|---|---|
| SKU | One distinct sellable item (e.g., 250 g strawberries punnet) |
| Batch / lot | Units produced or received together, sharing a lot code and date; the unit of traceability |
| Shelf life | Total time a product is expected to stay saleable under stated storage |
| Remaining shelf life (RSL) | Time left before the printed date, or before the estimated end of quality life, from today |
| Use-by / expiry date | Safety date; after it the product must not be sold (Codex and UAE) |
| Best-before date | Quality date; Codex allows sale after it, but the UAE draft standard does not |
| Freshness | Commercial quality perception; not a safety measure |
| FIFO | Issue stock in order of arrival |
| FEFO | Issue stock with the earliest expiry first |
| LIFO picking | Customers selecting the freshest units, which raises outdating of older stock |
| Inventory ageing | Distribution of stock by age or remaining life; e.g., 0–1/2–3/4–7/8+ day buckets |
| SLOB | Slow-moving and obsolete stock |
| Inventory turnover | Cost of goods sold ÷ average inventory at cost, over a period |
| Days of inventory (cover) | On-hand units ÷ average daily demand |
| Safety stock | Extra stock held to cover demand and lead-time uncertainty |
| Reorder point | Stock level that triggers an order in continuous review |
| Order-up-to level (S) | Target inventory position in periodic review; order = S − position |
| Order cycle / review period (R) | Interval between ordering decisions |
| Lead time (L) | Time from order to availability |
| MOQ | Minimum order quantity a supplier accepts |
| Case pack | Units per case; orders are rounded to whole cases |
| Fill rate | Share of demanded units served immediately from stock |
| On-shelf availability | Share of time or checks a product is on the shelf; only measurable with shelf data |
| Shrinkage | Inventory lost to theft, damage, admin error or spoilage |
| Spoilage / outdating | Units that reach end of life unsold |
| Food waste (retail) | Food removed from the supply chain at retail; distinct from loss upstream |
| Markdown | Price reduction, here to sell near-date stock |
| Sell-through | Units sold ÷ units available over a period |
| Gross margin | (Revenue − COGS) ÷ revenue |
| Stockout | Zero sellable stock when demand occurs |
| Lost sales | Demand not served that does not return |
| Demand censoring | Sales capped by available stock, so observed sales understate demand |
| Inventory redistribution / transshipment | Moving stock between locations at the same level |

---

## 9. Verified dataset feasibility matrix: one real anchor, everything else context

Access status reflects this session. **No data file was opened.** The sandbox proxy returned HTTP 403 for huggingface.co, and Kaggle, arXiv, Open-Meteo and Comtrade were unreachable. The access log is at `/home/claude/data_inspect/frn/ACCESS_LOG.txt`.

| Rank | Dataset | Owner | Coverage / time / grain | Key variables | Size / format | Licence | Forecasting / inventory / financial suitability | Access status |
|---|---|---|---|---|---|---|---|---|
| 1 | FreshRetailNet-50K | Dingdong-Inc (Wang et al. 2025) | China, 18 cities, 898 stores; 90 days (≈Mar–Jun 2024); store-SKU-day with 24 hourly values | Normalised sales, hourly stockout flags, discount, holiday, activity, daily weather | 4.85M rows, ≈115 MB, Parquet | CC BY 4.0 (code Apache-2.0) | High / Medium (censoring only) / None (normalised, no prices) | Card + paper + official code read; **data blocked** ([HF](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K)) |
| 2 | Corporación Favorita | Kaggle / Favorita | Ecuador, 54 stores, ≈4,400 items, daily 2013–2017 | Unit sales, perishable flag, promo flag, oil, holidays; zero-sale days absent | Kaggle CSV | Competition rules [UNVERIFIED] | Medium / Low / None | Docs via paper only ([arXiv 2204.07786](https://ar5iv.arxiv.org/html/2204.07786)); already used in Project 2 |
| 3 | M5 (Walmart) | Walmart / UNIC | US, 3 states; daily | 42,840 hierarchical series, prices, events | Kaggle | Not stated ([UNIC](https://www.unic.ac.cy/iff/research/forecasting/m-competitions/m5/)) | Medium / Low / Low | Docs only |
| 4 | dunnhumby Source Files | dunnhumby | US households/stores | Baskets; Breakfast at the Frat has prices (non-perishable) | Downloads | Terms not read ([dunnhumby](https://www.dunnhumby.com/source-files/)) | Low for this project | Docs only |
| 5 | USDA FSIS FoodKeeper | USDA FSIS | US consumer storage guidance | Storage times by product/condition | XLS/JSON | **CC0** ([data.gov](https://catalog.data.gov/dataset/fsis-foodkeeper-data)) | Shelf-life assumption labels only | Docs only |
| 5b | USDA AH-66 (2016) | USDA ARS | Commercial storage of produce | Temperature, humidity, approx. storage life | PDF | US Gov work (assumed public domain) ([AgEcon](https://ageconsearch.umn.edu/record/348552/files/ah66rev.pdf)) | Produce quality-life assumptions | Docs only |
| 6 | UNEP FWI 2024 / USDA LAFA / FAO FLW DB | UNEP / USDA ERS / FAO | Global/national aggregates | Waste and loss rates | PDF / XLS / app | UN / USDA / not shown | Context and assumption ranges | Docs only ([FAO FLW](https://www.fao.org/platform-food-loss-waste/flw-data/en/); [ERS](https://www.ers.usda.gov/data-products/food-availability-per-capita-data-system/)) |
| 7 | Open-Meteo | Open-Meteo / Copernicus | Global reanalysis | Weather | API | CC BY 4.0 ([licence](https://open-meteo.com/en/licence)) | Context for Abu Dhabi scenario | API blocked |
| 8 | FCSC UAE food imports; ADAFSA port shipments | Federal Customs / ADAFSA | UAE, 2010–2017; Abu Dhabi ports, 2016 | Weight, value; shipments by port | JSON API | CC BY 4.0 ([FCSC](https://opendata.fcsc.gov.ae/@federal-customs-authority/staple-food-direct-trade-import); [ADAFSA](https://opendata.fcsc.gov.ae/@abu-dhabi-agriculture-and-food-safety-authority/food-shipments-imported-through-abu-dhabi-ports-port-port-type-and-year)) | Context slide only | Docs only |
| 9 | UN Comtrade | UN | HS-coded trade | Imports by code | API, free key, 500 calls/day | Terms not stated ([wiki](https://comtradewiki.azurewebsites.net/?p=78)) | Context only | API blocked |

**Rejected or deprioritised.** Favorita is rejected as a primary source because reusing it would make the project look like a rerun of Project 2 ([README](https://github.com/akashgajjar07-hue/forecast-vs-instinct/blob/main/README.md)). M5 and dunnhumby are rejected because neither has stock status, perishable flags or waste. Rossmann, Instacart and Kaggle "food waste" sets are [UNVERIFIED] and not food-retail inventory data. No public dataset with real store-level waste or markdown-to-waste events was found.

**Minimum viable real-data foundation:** FreshRetailNet-50K for real intraday censoring, demand shape and covariates; FoodKeeper and AH-66 for labelled shelf-life assumptions; the draft UAE.S 150-1 maxima as legal caps (pending verification); and UNEP FWI 2024 as a context anchor.

**What these sources cannot tell us.** They cannot reveal (1) true demand during stockouts; (2) inventory on hand in units; (3) order history or lead times; (4) purchase cost, selling price, margin or absolute sales units; (5) lot age or remaining shelf life; (6) store-level waste or markdown quantities; (7) causal price elasticity, because FRN discount flags are observational and confounded by targeting; or (8) UAE consumer demand. The brief's interpretation rules all hold, and each one becomes a written limitation in the repository.

---

## 10. FreshRetailNet-50K feasibility: strong for intraday censoring, silent on inventory economics

**What the documentation says (all [DOC] or [CODE]; nothing [INSPECTED]).**

The card and paper describe the scale as 50,000 store–product series over 90 days from **898 stores in 18 Chinese cities**. The card says 865 perishable SKUs and the paper says 863; this is unresolved ([HF card](https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K); [arXiv](https://arxiv.org/html/2505.16319v1)). Categories are vegetables, meat/poultry/eggs, fruits, seafood, frozen and others, in a five-level hierarchy. The splits are 4.5M train rows and 350k eval rows. Combined with the official code, this is consistent with 90 days of history ending 2024-06-25 and a 7-day evaluation window from 2024-06-26 (DERIVED, not verified against data).

Each row is a store–product–day with `sale_amount` (daily, **globally normalised**), `hours_sale` (24 values), `hours_stock_status` (24 flags) and `stock_hour6_22_cnt`. It also carries `discount` (1.0 = none), `holiday_flag`, `activity_flag`, and daily precipitation, temperature, humidity and wind.

**Stockout semantics.** The paper derives the flag from hourly warehouse-management inventory: in stock if i_t > 0. **Raw inventory levels are not released.** The official code masks sales where `hours_stock_status == 1`, so **1 = out of stock** ([GitHub](https://github.com/Dingdong-Inc/frn-50k-baseline), `latent_demand_recovery/exp/data/generate_data.py`). The authors report about 20% organically occurring stockouts. They also report that restocking at 06:00 brings stockout rates below 2%, rising to a **26% peak by 20:00**. Whether "20%" refers to hours, days or series is not stated.

**Benchmark.** Latent-demand recovery is scored by a "Controlled MNAR Simulation". Synthetic censoring windows are placed over hours that were actually in stock (06:00–22:00), and WAPE/WPE is scored only on artificially masked days with no real stockout. TimesNet achieves 27.62% WAPE and 1.43% WPE. Forecasting with TFT on raw sales gives WAPE 31.75% and **WPE −7.37%**; on TimesNet-recovered demand it gives WAPE 29.02% and WPE 2.58%. That is the paper's 2.73-point gain ([arXiv](https://arxiv.org/html/2505.16319v1)). The authors list as limitations the short span (no long seasonality), weak results for sparse SKUs, and testing only two-stage methods.

**Verdict on each verification item in the brief.**

| Item | Finding | Status |
|---|---|---|
| Time series / stores / products | 50,000 / 898 / 865 (card) vs 863 (paper) | DOC; conflict |
| Geography | China, 18 cities, IDs encoded | DOC |
| Time coverage | ≈90 days, Mar–Jun 2024 | DOC (paper inconsistent: "three-month") |
| Granularity | Daily rows with 24 hourly values | DOC |
| Stockout annotations | Hourly, derived from WMS stock > 0; 1 = out of stock | DOC + CODE |
| Promotion / price / weather | Discount ratio and activity flag; **no price**; daily weather | DOC |
| Inventory levels | **Not released** | DOC |
| Batch-level shelf life | **Not available** | DOC |
| Latent demand | **Not observed**; benchmark uses simulated masking | DOC |
| Replenishment policy evaluation | Not directly; no orders, costs or quantities. Only through a simulation layer | Inference |
| Redistribution / commercial reuse | CC BY 4.0 allows both with attribution | DOC |

**Two caveats the inspection must resolve.** First, the paper calls the units "stores". Whether these are walk-in stores or fulfilment points affects whether customer-picking (LIFO) behaviour is relevant to the source data; this is the author's open question, not a documented fact. Second, an hour flagged out-of-stock may still carry positive sales if stock ran out mid-hour.

**Pre-coding condition.** Akash must run the unrun script `/home/claude/scripts/frn_inspect.py` on his own machine (`pip install huggingface_hub pandas pyarrow; python -I frn_inspect.py OUTDIR`). It reads the eval split plus one train shard to stay under 2 GB of RAM. It reports dtypes, date range, store/product/series counts, stockout-hour share (all 24 hours and 06:00–22:00), the share of store–product–days with any stockout, mean sales on stockout and non-stockout days, the hourly stockout profile, the discount share and three sample records. This report recommends adding three checks before running it: (a) the share of flagged hours with positive `hours_sale`; (b) whether `sale_amount` equals the sum of `hours_sale`; (c) the distribution of the first stockout hour per day. **No figure from that script exists yet, and none may be quoted until it has run.**

---

## 11. Real versus simulated data strategy: borrow shapes, never borrow nationality

The brief's two-layer architecture is adopted, with one explicit bridge.

**Layer 1: Real-World Fresh Retail Observatory (REAL, DERIVED).** This layer uses FreshRetailNet-50K, restricted to a manageable subset: for example, two or three categories that resemble the Layer 2 SKUs (vegetables, fruits, eggs/dairy-like), and a few hundred series chosen *before* looking at outcomes using a documented rule. It produces four outputs:

1. **Stockout Hours**: hourly stockout profiles by category.
2. **Intraday sales shapes** w(h), estimated on non-stockout days.
3. **Day-of-week multipliers and dispersion** of demand after stockout adjustment.
4. **A censoring-correction evaluation** under artificial masking.

**Bridge (DERIVED → ASSUMED).** The Layer 1 shapes become *dimensionless* parameters: intraday profile, DOW pattern, coefficient of variation and stockout timing. Layer 2 scales them with ASSUMED AED-denominated volumes. Every chart that uses them carries the line: *"Demand pattern shapes derived from Chinese fresh-retail data (FreshRetailNet-50K, CC BY 4.0); volumes, prices and network are fictional; this is not UAE demand."*

**Layer 2: Fictional Abu Dhabi Fresh Network (ASSUMED, SIMULATED).** The recommended scale is **1 illustrative DC (KEZAD-style) and 3 stores, 6 SKUs in 3 shelf-life classes**, simulated daily for 364 days after a 28-day warm-up. That scale is enough to show heterogeneity without sprawl. Project 1 used 4 stores and 70 SKUs for a different problem, and Before It Spoils needs depth per lot, not breadth.

| SKU (illustrative) | Shelf-life class | Date regime | Shelf-life basis |
|---|---|---|---|
| Pasteurised milk 1 L | Short (≤5 days) | Expiry; regulatory maximum 5 days in draft UAE.S 150-1 | Legal cap (verify) + ASSUMED RSL-at-receipt distribution |
| Bagged salad leaves | Short (3–6 days) | Printed date | ASSUMED, practitioner check |
| Strawberries punnet | Short (produce, undated) | Exempt from expiry dating in draft; packing date | AH-66 quality estimate, conservative |
| Plain yoghurt | Medium | Printed date (maximum 90 days in draft for heat-treated type) | ASSUMED supplier-printed life |
| Tomatoes (loose) | Medium (produce, undated) | Exempt | AH-66 quality estimate |
| Daily bread | 1 day | Exempt if eaten within 24 h | ASSUMED |

Raw chicken and fish are **deferred**. Their 3-day legal maxima and high-risk cold-chain rules raise the safety stakes without adding analytical novelty.

**Input classification register (excerpt; the full register becomes `assumptions.csv`).**

| Input | Label | Source / rationale |
|---|---|---|
| Hourly stockout pattern, intraday shape, DOW pattern | REAL → DERIVED | FRN (after inspection) |
| Daily demand volume per SKU-store | ASSUMED | Scaled; sensitivity ±50% |
| Demand realisations | SIMULATED | Negative binomial with DERIVED shape parameters |
| Remaining shelf life at receipt | ASSUMED | Distribution per SKU; stress-tested; practitioner check |
| Lead time (local 1 day; air import 2–4 days; sea 10–20 days) | ASSUMED | Practitioner check; not UAE data |
| Case pack, MOQ | ASSUMED | Practitioner check |
| Unit cost, price (AED) | ASSUMED | Margin bands, e.g., 20–40% gross margin; no UAE price data used |
| Disposal cost per unit | ASSUMED | Small; sensitivity |
| Customer LIFO-picking share p | ASSUMED | {0, 0.3, 0.6} ([van Donselaar et al. 2006](https://research.tue.nl/en/publications/inventory-control-of-perishables-in-supermarkets/)) |
| Inventory record error | ASSUMED | Stress test motivated by 65% inaccurate records in one retailer ([DeHoratius & Raman 2008](https://ideas.repec.org/a/inm/ormnsc/v54y2008i4p627-641.html)) |
| Ramadan / summer effects | ASSUMED | Scenario only (Section 5) |
| Legal maximum shelf lives | REAL (draft) | WTO TBT notification; verify in-force text |
| Elasticity | ASSUMED, HYPOTHETICAL | Low / medium / high bands |

---

## 12. Commercial and academic competitive landscape: vendors sell outcomes nobody has audited

The market splits into three layers. **Enterprise planning suites** (RELEX, Blue Yonder) forecast and replenish across stores and DCs. **Fresh-specialist ordering apps** (Afresh in the US, Freshflow in Germany and France) sell store-level fresh ordering. **Waste-measurement and surplus tools** (Winnow in kitchens; Too Good To Go and Peekabox for surplus) operate downstream of the order and do not forecast retail demand.

| Vendor | What it does (verified) | Published claim | Method audit |
|---|---|---|---|
| RELEX | Forecasting, replenishment, space; MAF/Carrefour (2021), LuLu (2025) | Ametller Origen: **−30% fresh spoilage** in a one-store, three-month pilot (2019); full rollout fresh result "significant reduction", no number ([RELEX case](https://www.relexsolutions.com/resources/case-ametller-origen-group/)) | Single store; COVID demand shock; master-data and process changes at the same time; vendor-authored |
| Blue Yonder | Fresh demand planning; Supermercados Peruanos | Accuracy 65–70% → 90–95% "for some products"; no waste figure ([Blue Yonder](https://blueyonder.com/customers/supermercados-peruanos)) | Undefined metric; cherry-picked SKUs; accuracy ≠ waste |
| Afresh | Started with fresh ordering, now full-store; $34M raise Apr 2026 | "Up to 25%" shrink reduction, +3% sales ([Shelby Report](https://theshelbyreport.com/2026/04/21/afresh-raises-34m-to-scale-ai-across-grocery-industry/)) | "Up to" = best case; funding context. Competitor Lokad credits Afresh's published hidden-state inventory model but notes ROI is unproven ([Lokad](https://www.lokad.com/review-of-afresh-com/)) |
| Freshflow | Staff app for daily produce checks | "Up to 30% less fresh food waste" ([The Grocer](https://www.thegrocer.co.uk/news/ai-startup-wins-10m-to-cut-fresh-food-waste-with-staff-app/719649.article)) | No methodology |
| Shelf Engine | Perishable ordering; **acquired by Crisp**, Mar 2025 | — | Consolidation signal ([GeekWire](https://www.geekwire.com/2025/seattle-startup-shelf-engine-acquired-by-retail-data-company-crisp/)) |
| Winnow | Camera/scale waste measurement in food service | Hilton UAE, 13–14 hotels, breakfast, 4 months: −62% ([Hilton](https://stories.hilton.com/emea/releases/hilton-green-breakfast-records-62-percent-reduction-in-food-waste-uae)) | Baseline taken at install; bundled coaching and nudges; Hawthorne effect |
| Too Good To Go | Surplus marketplace; 11 Lagardère travel-retail outlets in Abu Dhabi ([FTN News](https://ftnnews.com/?p=59205)) | — | Travel retail, not general UAE launch |
| Peekabox (UAE) | End-of-day surplus at 50–70% off; 1,000+ shops ([The National, 14 May 2026](https://www.thenationalnews.com/news/uae/2026/05/14/uae-start-up-sells-surplus-food-at-discount-prices-to-cut-waste-and-ease-cost-of-living/)) | — | Downstream channel |
| Wasteless | Dynamic expiry pricing; profiles at FAO and EIT Food | — | **Current status unconfirmed** ([FAO](https://agritechobservatory.review.fao.org/en/wasteless)) |

SAP, Oracle Retail, o9, ToolsGroup, Invafresh, Orbisk, Leanpath and Flashfood were **not verified** this session and are not described here. Gartner's 2025 Magic Quadrant names RELEX a Leader, but it ranks capability, not outcomes ([Gartner](https://www.gartner.com/en/documents/6356179)).

**None of the headline savings has a control group, a disclosed baseline quantity or an independent audit.** Pre/post pilot results absorb seasonality, regression to the mean (pilots tend to go into the worst stores) and concurrent process changes. They should be read as upper bounds, not causal estimates.

The academic evidence is model-based and supports the *mechanism*. Haijema et al. (2025) used stochastic dynamic programming and simulation for a product with a 3–5-day life. Discounting in the last two days raised profit by **3.8%** against no discounting and cut waste from **5.6% to 3.6%** ([IJPE](https://www.sciencedirect.com/science/article/pii/S0925527325003093)). Sanders's grocery field data (Pick 'n Save bread, 97 stores) suggests expiry-based dynamic pricing lowers waste by about **21%** and raises gross margin by about **3%**. A tenfold rise in disposal cost lowers waste by only about 4% ([UC San Diego Today](https://today.ucsd.edu/story/dynamic-pricing-could-cut-greenhouse-gas-emissions-from-landfills-far-more-than-organic-waste-bans)); the published citation is [V-partial]. A 2026 preprint models joint ordering and markdown with age-tracked inventory and cannibalisation ([arXiv 2608.23046](https://arxiv.org/html/2608.23046v1)).

**What remains hard** is inputs and execution, not algorithms. The difficulties are inventory record inaccuracy (65% of about 370,000 records were inaccurate in DeHoratius & Raman, 2008 — [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v54y2008i4p627-641.html)), missing lot-level expiry data, commercial rules such as display minimums, and master-data upkeep ([Lokad](https://www.lokad.com/review-of-afresh-com/)).

**What this project can honestly demonstrate:** a transparent, reproducible method for lot-level perishable decisions, benchmarked against competent baselines and stress-tested on inputs that real systems get wrong. **What it must not claim:** global novelty, any "X% waste reduction" for a real retailer, or GCC deployment insight beyond public press releases. A short "How to read a vendor claim" appendix, built from the audit table above, is a cheap and distinctive interview asset.

---

## 13. Original feature concepts and ranking: four exceptional experiences, not twelve workspaces

Each concept was evaluated against employer relevance, business value, data, analytics, realism, effort, storytelling, ethical risk and differentiation. Ratings are the author's judgement.

| Concept | Verdict | Employer relevance | Data | Effort | Ethical / safety risk | Differentiation | Rationale |
|---|---|---|---|---|---|---|---|
| **The Freshness Clock** | **Essential — signature** | High (ageing, expiry, replenishment) | SIMULATED lots; DERIVED shapes | High | Medium: must not imply safety | **New** | The one experience no prior project can show: lots ageing, FEFO consumption, expiry |
| **Waste–Availability Frontier** | **Essential — complement** | High (availability vs waste is the M&S Food head-of-planning brief) | SIMULATED | Medium | Low | New in form; Project 3 had a capital frontier, so the visual must differ | Fair comparison device: compare policies at matched fill rate |
| **The Freshness Passport** | **Essential — as a lot drawer inside the Clock** | High (batch management, traceability) | SIMULATED + rules | Low | Must show eligibility gates and human approval | New | Auditable per-lot record: receipt, RSL, quantity, expected sales before expiry, eligibility gate, actions |
| **The Order That Should Not Be Placed** | **Essential — as the Clock's order explanation** | High (MRP with shelf life, SLOB) | SIMULATED | Low–Medium | Low | New | Shows projected outdating of the next order vs stockout risk of not ordering |
| **Stockout Hours (real-data panel)** | **Essential — supporting** | Medium | **REAL** FRN | Medium | Low | Different from Project 1 (hourly, real) | Memorable real observation; feeds demand inputs |
| Lot survival curves (new idea) | Optional — high value | Medium | SIMULATED | Low | Low | **New analytic** | Kaplan–Meier "share of lot unsold by day since receipt"; sold-out lots are right-censored for spoilage |
| Minimum remaining-life-on-receipt rule (new idea) | Optional — high value | High (receiving, supplier terms) | SIMULATED | Low | Low | New | Tests receiving acceptance thresholds; connects procurement to waste |
| Case-pack / MOQ waste lens (new idea) | Optional — high value | High (MOQs in Agthia ad) | SIMULATED | Low | Low | New in perishable form | Rounding up forces structural waste for slow movers |
| Waste Anatomy | Optional | Medium | SIMULATED, model-defined attribution | Medium | Risk of false causal language | New | Only with counterfactual-replay attribution (Section 21) and a "model-defined, not real-world cause" label |
| Price of Freshness + Smart Markdown Lab | **Merged** into one Optional-core "Last-Days Markdown" module | Low–Medium (2/12 ads) | HYPOTHETICAL elasticity | Medium | Must not imply discounted goods always sell | Different from Project 1's season-end ladders | One decision: discount depth on days D-1/D-0 by elasticity band |
| Empty Shelf Paradox | Optional — as one experiment chart, not a workspace | Medium | SIMULATED | Low | Low | **Duplicates** Project 1's thesis | Run the spiral-down test once; report honestly |
| Hidden Demand Engine (headline) | **Rejected as headline**; retained as Stockout Hours | — | — | — | — | Duplicates Project 1 | See Section 2 |
| Redistribution Dilemma | Deferred | Medium | SIMULATED | High | Quality and cold-chain risk on transfer | Project 1 did transfers | Revisit only if core finishes early |
| Freshness Opportunity Map | Rejected (merge into an exception table) | Low | — | Medium | Low | Projects 2–3 had exception inboxes | Avoid a third inbox |
| AI chatbot | Rejected | Low | — | Medium | High (hallucinated safety claims) | — | Brief explicitly warns against it |

---

## 14. Hidden demand estimation methodology: hourly flags let us estimate timing, never truth

**Definitions.** Latent demand D_t is what customers would have bought with unlimited stock. Available inventory I_t is the sellable stock. Observed sales are **S_t = min(D_t, I_t)**. Unmet demand is **U_t = (D_t − I_t)^+ = D_t − S_t**. *Lost sales* means U_t is gone, the right assumption for fresh grocery ([Bijvank & Vis 2011](https://ideas.repec.org/a/eee/ejores/v215y2011i1p1-13.html)). *Deferred demand* means U_t returns later. *Substitution* means part of U_t moves to another SKU and inflates that SKU's sales. Nahmias put it simply: in lost-sales systems "demand is not observed; one knows only that demand is larger than sales" ([IDEAS](https://ideas.repec.org/a/wly/navres/v41y1994i6p739-757.html)).

**Why naive forecasts are biased low:** E[S_t] = E[D_t] − E[(D_t − I_t)^+] ≤ E[D_t], with equality only if stockouts never happen. If a policy re-estimates demand from its own censored sales, lower forecasts lead to lower orders, then more censoring and lower forecasts again. Cooper, Homem-de-Mello & Kleywegt (2006) formalised this "spiral-down" in revenue management ([IDEAS](https://ideas.repec.org/a/inm/oropre/v54y2006i5p968-987.html)). It is a formal analogue for the Empty Shelf Paradox, not evidence about groceries, and no grocery-specific spiral-down paper was verified.

**Method ladder (compare each against simple transparent baselines).**

| Method | Formulation | Needs | Role |
|---|---|---|---|
| M0 Raw sales | D̂ = S | — | Naive reference |
| M1 In-stock-day average | Mean of S over days with no stockout | Daily flag | Project 1's method; biased if stockouts coincide with high-demand days |
| M2 **Stockout-time rescaling** | D̂_t = S_t / W(τ_t), where W(τ) = Σ_{h<τ} w(h) is the cumulative intraday share before stockout hour τ | Hourly flags + intraday profile w(h) from non-stockout days | **New core method**; empirical counterpart of Jain, Rudi & Wang (2015) |
| M3 Censored NB / Tobit MLE | L = Π_{uncensored} f(s_t; μ_t) × Π_{censored} P(D ≥ I_t; μ_t), μ_t = exp(x_t'β) | Covariates (DOW, discount, weather) | Probabilistic; gives a full distribution |
| M4 Kaplan–Meier | Ŝ(d) = Π_{d_j ≤ d}(1 − e_j/n_j) | i.i.d. assumption | Non-parametric check ([Huh et al. 2011](https://ideas.repec.org/a/inm/oropre/v59y2011i4p929-941.html)); `lifelines` |
| M5 Official FRN baselines | TimesNet/DLinear recovery (code, not re-implemented) | Repo | Reference point only |

**Worked example (HYPOTHETICAL).** A strawberry SKU sells 30 units and stocks out at 16:00. The intraday profile from non-stockout days says 60% of daily demand normally occurs before 16:00. Then D̂ = 30 / 0.60 = **50**. If the profile share is uncertain between 0.50 and 0.70, the estimate ranges from 30/0.70 = **42.9** to 30/0.50 = **60**. The method gives an interval, not a recovered truth. In comparison, M1 would replace the day with the average of in-stock days, ignoring that this day's demand may have been unusually high.

**Leakage controls.** (a) A day's own hourly stockout flags may be used to *reconstruct* that day's demand, but never as features to *forecast* it. (b) Future discount and activity flags are allowed only in a declared "promotion plan known" scenario. (c) Actual weather for forecast days is perfect foresight; use lagged or climatological weather, or label the result. (d) Intraday profiles are estimated only on the training window. (e) Series selection is fixed before any outcome is examined.

**Evaluation: the brief's four-way distinction kept separate.**

1. **Performance on known uncensored periods:** standard forecast metrics on in-stock days.
2. **Evaluation under artificial censoring:** apply synthetic caps or masks to fully in-stock days, replaying the real stockout-hour distribution as in FRN's controlled MNAR protocol, then score bias, MAE and pinball against the known truth.
3. **Model-based estimates of hidden demand on real stockout days:** reported as intervals with no accuracy claim.
4. **Actual unobserved counterfactual demand:** stated as unknowable.

The value of any method is then measured **through inventory outcomes** in Layer 2: does using M2 or M3 demand change fill rate, waste and margin at matched service, compared with M0 and M1?

---

## 15. Forecasting methodology: one honest distribution beats another bake-off

Projects 2 and 3 already ran model bake-offs (naive, Holt-Winters and LightGBM; the Croston family) and conformal intervals ([Project 2 README](https://github.com/akashgajjar07-hue/forecast-vs-instinct/blob/main/README.md); [Project 3 README](https://github.com/akashgajjar07-hue/grounded-no-more/blob/main/README.md)). Before It Spoils should therefore use **one transparent distributional forecast** and spend its effort on what the forecast does to lots.

**Champion (frozen in advance).** A seasonal (day-of-week) mean on stockout-adjusted demand, with negative binomial dispersion fitted on uncensored observations. Quantiles come from the fitted distribution. **Optional challenger:** a LightGBM quantile model, run once and reported in an appendix only if it changes decisions. This choice deliberately avoids repeating Project 2's conformal machinery.

**Metrics.** Bias (scaled: Σ(ŷ − y)/Σy) is primary, because censoring creates bias, not just variance. Also report MASE, pinball loss at **τ = critical ratio** (the newsvendor-optimal order is exactly that quantile, so this is the decision-aligned metric), and coverage of the protection-interval demand quantile.

**Why better statistical accuracy may not mean better decisions.** Kourentzes, Trapero & Barrow (2020) show that optimising forecasts for accuracy or likelihood "does not always lead to better inventory performance" ([IDEAS](https://ideas.repec.org/a/eee/proeco/v225y2020ics0925527319304323.html)). For perishables, inventory economics is asymmetric and shelf life truncates the protection interval. A forecast with lower WAPE but a fatter right tail can raise waste. The experiment therefore reports forecast metrics *beside* decision metrics (waste, fill, margin) and tests H5 (Section 20) directly.

---

## 16. Perishable inventory methodology: the age vector is the state

### Formulation

For location ℓ, SKU i and day t, the state is the **age vector** x = (x_1, …, x_m), where x_j is the number of sellable units with j days of remaining life (j = 1 means last sellable day). The pipeline of outstanding orders q_{t−L+1}, …, q_{t−1} is part of the state. The optimal policy depends on the whole vector, which is why exact dynamic programming becomes intractable beyond a few days of life ([Fries 1975, R]; [Karaesmen et al. 2011](https://ideas.repec.org/h/spr/isochp/978-1-4419-6485-4_15.html)).

**Lot-level conservation (every lot b, every day t):**

I^close_{b,t} = I^open_{b,t} + R_{b,t} + T^in_{b,t} − S_{b,t} − T^out_{b,t} − W_{b,t} − H_{b,t} − A_{b,t}

Here R is receipts, T is transfers, S is sales, W is expiry waste, H is moves to the quarantine/hold state, and A is record adjustments (shrink and count corrections). All terms are ≥ 0, and S + T^out + W + H ≤ I^open + R + T^in. A unit leaves the sellable state **through exactly one** of S, T^out, W, H or A within a period. Units in hold are neither sellable nor waste until a human disposition is recorded. Waste W_{b,t} > 0 is allowed only when the lot's remaining life reaches zero or a gate fails. **Automated test:** for every lot, Σ receipts = Σ sales + Σ transfers out + Σ waste + Σ held + Σ adjustments + closing stock, to the unit.

**Issuing.** For FEFO, sort lots by expiry. Lot k's issue is min(x_k, (d − Σ_{e(i)<e(k)} issued_i)^+). FIFO sorts by arrival. Customer picking mixes FEFO-from-backroom with a share p of shoppers picking LIFO from the shelf ([van Donselaar et al. 2006](https://research.tue.nl/en/publications/inventory-control-of-perishables-in-supermarkets/)).

**Ageing and outdating.** Waste W_t = x_1 remaining after demand. Then x_j ← x_{j+1}, and an arrival enters at its RSL-at-receipt (not necessarily m).

**Cost per period (economic, not P&L):** c·q_t + h·Σ_j x_j + π·U_t + w·W_t. Here π is lost margin and w is the cost of a wasted unit (purchase cost minus salvage, plus disposal). The P&L identity is in Section 17.

### Event sequence within each simulated day

```
 DAY t  ─────────────────────────────────────────────────────────────────────────►
 ┌──────────┐  ┌────────────────┐  ┌────────────┐  ┌─────────────┐  ┌──────────────┐
 │1 RECEIPT │─►│2 ELIGIBILITY   │─►│3 ALLOCATE  │─►│4 PRICE SET  │─►│5 DEMAND      │
 │ lots due │  │  GATE (Sec.23) │  │ DC→stores; │  │ (markdown   │  │ sales=min(D, │
 │ arrive w/│  │ fail → HOLD H  │  │ backroom→  │  │  policy, if │  │ sellable);   │
 │ RSL@rcpt │  │ (not sellable) │  │ shelf FEFO │  │  any)       │  │ FEFO/LIFO mix│
 └──────────┘  └────────────────┘  └────────────┘  └─────────────┘  └──────┬───────┘
                                                                           │ U=lost
 ┌───────────────┐  ┌─────────────────────────┐  ┌──────────────────────┐  │
 │8 AGE          │◄─│7 REPLENISHMENT DECISION │◄─│6 EXPIRY PROCESSING   │◄─┘
 │ RSL −1 all    │  │ end-of-day position,    │  │ lots with RSL=1 left │
 │ lots; pipeline│  │ projected outdating;    │  │ unsold → WASTE W     │
 │ advances      │  │ case pack / MOQ round   │  │ (write-off at cost)  │
 └───────────────┘  └─────────────────────────┘  └──────────────────────┘
```

**Sensitivity to ordering (reported, not hidden).** Expiring *before* demand makes last-day units unsellable and raises waste; this mirrors a store policy of pulling stock the day before its date. Ordering *before* demand uses stale information. Receipt *after* demand makes same-day stock unavailable and raises lost sales. The primary sequence is the one above, and one alternative ("pull at start of last day") is run as a robustness check across all policies ([methods notes; no canonical citation verified]).

### Replenishment policies

**(R,S) order-up-to with lost sales.** S = μ_{R+L} + z·σ_{R+L}, with σ_{R+L} = √(E[R+L]·σ_d² + μ_d²·Var(L)), and q = (S − IP)^+, where IP = on hand + on order under lost sales. This is an approximation under lost sales and perishability, validated by simulation ([Bijvank & Vis 2011](https://ideas.repec.org/a/eee/ejores/v215y2011i1p1-13.html)).

**Outdating-aware (EWA-style).** q = (S − IP + Ê[outdating over R+L])^+. Expected outdating comes from projecting each age cohort forward against forecast demand under the issuing rule ([Broekmeulen & van Donselaar 2009](https://www.econbiz.de/Record/a-heuristic-to-manage-perishable-inventory-with-batch-ordering-positive-lead-times-and-time-varying-demand-broekmeulen-rob/10003904595)).

**Hybrid cap (Haijema–Minner-type).** q = min((S − IP)^+, Q_max), tuned by grid ([IDEAS](https://ideas.repec.org/a/eee/proeco/v181y2016ipap215-225.html)).

**Case packs.** Round up: n = ⌈q/CP⌉·CP. This adds on average about CP/2 units per order, which is the author's uniform-rounding approximation.

**Worked outdating-aware example (HYPOTHETICAL, reproducible).** Review is daily (R = 1), lead time L = 2, and daily demand is N(40, 12²) i.i.d. With a 95% target, z = 1.645, μ_{R+L} = 120 and σ_{R+L} = 12√3 = 20.78, so S = 120 + 34.19 = **154.2 → 155**.

At the end of day t, on-hand stock is 60 units with last sellable day t+1 plus 30 units with four days left. A pipeline of 40 units arrives at t+1, and today's order would arrive at t+2. IP = 60 + 30 + 40 = **130**. The naive order is 155 − 130 = **25**.

Under FEFO, tomorrow's demand draws first on the 60 old units. Expected outdating is E[(60 − D)^+] = (60 − 40) + 12·G(1.667) = 20 + 12 × 0.0198 = **20.24**, where G is the standard normal loss function. Usable IP = 130 − 20.24 = 109.76, so the outdating-aware order is 155 − 109.76 = **45.2**, which rounds to **48** with a case pack of 12.

The counter-intuitive lesson is that outdating-aware ordering can *increase* the order. The 20 doomed units are already sunk, and counting them as available starves day t+2. "The Order That Should Not Be Placed" is the converse case: when usable position plus the pipeline already covers demand up to the new lot's expiry, any extra order is mostly projected waste.

**Libraries:** NumPy (vectorised over seeds), SciPy (distributions, optimisation), pandas/Polars, lifelines (KM), DuckDB.

**Simpler alternatives:** min/max with a blanket 95% target, which serves as the baseline.

**Explanation for an early-career planner:** "The system thinks it has 130 units, but 20 of them will be in the bin tomorrow night. Order as if you have 110."

---

## 17. Markdown and commercial decision framework: count each dirham of cost exactly once

### Accounting identity

The simulation keeps one at-cost inventory ledger and one revenue ledger. All values are in AED and over a defined horizon.

| Quantity | Definition | Note |
|---|---|---|
| Procurement spend | Σ c·q (units received × unit cost) | Cash/working-capital view |
| COGS (sold) | Σ c × units sold | Expensed at sale |
| Waste write-off | Σ c × units wasted | Expensed at expiry; **not** added again as lost revenue |
| Closing inventory at cost | Σ c × closing units | Balance sheet |
| **Identity** | Procurement spend + opening inventory at cost = COGS + write-off + closing inventory at cost (+ held stock at cost) | Tested every run |
| Revenue | Σ price paid × units sold | Includes markdown sales at reduced price |
| Markdown revenue reduction | Σ (p0 − p) × units sold at markdown | **Memo item**; already reflected in revenue, never subtracted twice |
| Gross profit | Revenue − COGS | — |
| Contribution after waste | Gross profit − write-off − disposal cost − transfer cost − holding cost | Headline commercial metric |
| Lost-sales margin | Σ (p0 − c) × U_t | **Opportunity metric**, reported separately and never booked in P&L |
| Disposal cost | Per wasted unit, ASSUMED | Operating cost |
| Carrying cost | h × average inventory at cost | ASSUMED rate |
| Transfer cost | Per transfer, if transfers are enabled | Deferred in v1 |

Selling below cost is allowed in a markdown only as the recovery of a sunk cost. The decision rule compares future cash flows (markdown revenue against disposal cost), not against the original purchase price.

### Should markdown be in scope?

Only as a **bounded optional-core module**: one decision (discount depth on days D-1 and D-0) for SKUs with printed dates. Three reasons support the limit. Only 2 of 12 ads mention promotions or markdown. FRN's discount flags cannot identify causal elasticity, because markdowns are triggered by low sales or old stock and the estimate is endogenous. And Project 1 already showed markdown ladders. The module is justified because markdown timing by *remaining life* is the perishable-specific mechanism with supporting evidence (Haijema et al. 2025; Sanders).

**Demand response (HYPOTHETICAL).** D(p) = D0·(p/p0)^ε with ε ∈ {−1 (low), −2 (medium), −4 (high)}. These bands are illustrative assumptions, not estimates. The model is deterministic for clarity; the simulation uses stochastic demand.

### Worked markdown example (HYPOTHETICAL)

The setup is a printed-date SKU with **40 units** left at the start of its last sellable day. The regular price is AED 10, unit cost AED 6 (already spent, so the AED 240 is **sunk** and identical across options), and disposal costs AED 0.50 per unit. Net recovery = revenue − disposal.

| Base demand D0 at full price | ε | Discount | Demand | Sold | Wasted | Revenue | Disposal | **Net recovery** |
|---|---|---|---|---|---|---|---|---|
| 25 (fast seller) | any | 0% | 25.0 | 25.0 | 15.0 | 250.00 | 7.50 | **242.50** |
| 25 | −1 | 30% | 35.7 | 35.7 | 4.3 | 250.00 | 2.14 | 247.86 |
| 25 | −1 | 50% | 50.0 | 40 | 0 | 200.00 | 0 | 200.00 |
| 25 | −2 | 30% | 51.0 | 40 | 0 | 280.00 | 0 | **280.00** |
| 25 | −2 | 50% | 100.0 | 40 | 0 | 200.00 | 0 | 200.00 |
| 25 | −4 | 30% | 104.1 | 40 | 0 | 280.00 | 0 | 280.00 |
| 10 (slow seller) | any | 0% | 10.0 | 10.0 | 30.0 | 100.00 | 15.00 | 85.00 |
| 10 | −1 | 30% | 14.3 | 14.3 | 25.7 | 100.00 | 12.86 | 87.14 |
| 10 | −1 | 50% | 20.0 | 20.0 | 20.0 | 100.00 | 10.00 | 90.00 |
| 10 | −2 | 30% | 20.4 | 20.4 | 19.6 | 142.86 | 9.80 | 133.06 |
| 10 | −2 | 50% | 40.0 | 40 | 0 | 200.00 | 0 | **200.00** |
| 10 | −4 | 30% | 41.6 | 40 | 0 | 280.00 | 0 | **280.00** |

The example teaches four things. First, at **unit elasticity (ε = −1) revenue is unchanged by discounting** (p × D is constant until stock binds). The markdown cuts waste but adds almost nothing commercially. Second, **over-discounting destroys value** once stock binds: 50% off sells out but earns less than 30% off whenever 30% already clears the lot. Third, the right depth depends on an elasticity the data cannot identify, which is why the module must show all three bands side by side. Fourth, an all-day markdown **cannibalises full-price morning sales**. An evening-only markdown avoids that, and FRN's intraday sales profile (REAL shape, DERIVED share) can inform *when* in the day to cut. That timing question is the project's genuinely data-linked markdown insight.

The module must report the cases where markdown fails, such as low elasticity, or competition with fresher stock of the same SKU in which a discount on old lots draws demand away from new ones. It must never assume discounted products always sell.

---

## 18. Hand-worked representative case: FEFO beats FIFO only when arrivals are out of date order

### Case 1: FEFO vs FIFO, multi-batch (HYPOTHETICAL; reproducible in Excel)

One SKU, one store, four days. Each lot is sellable **through the end of** its last sellable day. The daily sequence is receive → issue → expire → close. There is no replenishment decision inside the example, so both rules face identical receipts and demand.

| Lot | Received | Units | Last sellable day | Note |
|---|---|---|---|---|
| A | Opening stock (day 0) | 20 | Day 4 | Older arrival, longer life |
| B | Start of day 1 | 30 | Day 2 | **Short-dated on receipt** (e.g., supplier shipped old stock) |
| C | Start of day 3 | 20 | Day 6 | Fresh delivery |

Demand: **15 units per day** on days 1–4 (total 60).

**FIFO (issue by arrival order: A → B → C)**

| Day | Opening (A/B/C) | Receipt | Issued from | Sold | Lost | Expired (waste) | Closing (A/B/C) |
|---|---|---|---|---|---|---|---|
| 1 | 20 / – / – | B +30 | A 15 | 15 | 0 | 0 | 5 / 30 / – |
| 2 | 5 / 30 / – | — | A 5, B 10 | 15 | 0 | **B 20** | 0 / 0 / – |
| 3 | 0 / 0 / – | C +20 | C 15 | 15 | 0 | 0 | 0 / 0 / 5 |
| 4 | 0 / 0 / 5 | — | C 5 | 5 | **10** | 0 | 0 / 0 / 0 |
| **Total** | | **70 in** | | **50** | **10** | **20** | **0** |

**FEFO (issue by earliest last sellable day: B → A → C)**

| Day | Opening (A/B/C) | Receipt | Issued from | Sold | Lost | Expired (waste) | Closing (A/B/C) |
|---|---|---|---|---|---|---|---|
| 1 | 20 / – / – | B +30 | B 15 | 15 | 0 | 0 | 20 / 15 / – |
| 2 | 20 / 15 / – | — | B 15 | 15 | 0 | 0 | 20 / 0 / – |
| 3 | 20 / 0 / – | C +20 | A 15 | 15 | 0 | 0 | 5 / 0 / 20 |
| 4 | 5 / 0 / 20 | — | A 5, C 10 | 15 | 0 | 0 (A empty) | 0 / 0 / 10 |
| **Total** | | **70 in** | | **60** | **0** | **0** | **10 (lot C, sellable to day 6)** |

**Conservation check.** FIFO: 70 = 50 sold + 20 wasted + 0 closing. FEFO: 70 = 60 sold + 0 wasted + 10 closing. Lost sales are unmet *demand* and are not inventory: FIFO 60 demand = 50 sold + 10 lost; FEFO 60 = 60 + 0.

**Commercial check** (price AED 10, cost AED 6). Procurement is 70 × 6 = AED 420 under both rules.

| | FIFO | FEFO |
|---|---|---|
| Revenue | 500 | 600 |
| COGS (sold × 6) | 300 | 360 |
| Waste write-off (× 6) | 120 | 0 |
| Closing inventory at cost | 0 | 60 |
| Identity: 420 = COGS + write-off + closing | 300 + 120 + 0 ✓ | 360 + 0 + 60 ✓ |
| Gross profit after write-off | 80 | 240 |
| Lost-sales margin (memo, 10 × 4) | 40 | 0 |

**Why the rules differ, and when they would not.** FIFO assumes the oldest arrival expires first. Lot B broke that assumption, because it arrived later but expired sooner. If receipts arrive in expiry order (non-decreasing expiry), **FIFO and FEFO issue identically**. That gives the experiment a built-in negative control (Hypothesis H1, Section 20). FEFO is also not a cure-all. If shoppers pick the freshest units from the shelf, backroom FEFO only partly survives. At network level, FEFO at the DC can send short-dated stock to slow stores, shifting waste downstream rather than removing it.

**Excel layout.** Use one row per day–lot combination with columns `Day, Lot, Received, LastSellableDay, Opening, Receipt, Available, PriorityRank, DemandRemainingBefore, Issued, Expired, Closing`.

- `Available = Opening + Receipt`.
- For FEFO, `PriorityRank` = rank of `LastSellableDay` among lots with `Available>0`; for FIFO, rank of `Received`.
- `DemandRemainingBefore = MAX(0, Demand − SUMIFS(Issued, Day, this day, PriorityRank, "<"&this rank))`.
- `Issued = MIN(Available, DemandRemainingBefore)`.
- `Expired = IF(LastSellableDay=Day, Available − Issued, 0)`.
- `Closing = Available − Issued − Expired`.
- Next day's `Opening` is this day's `Closing`.
- A check cell asserts `SUM(Receipt)+opening = SUM(Issued)+SUM(Expired)+final Closing`.

### Case 2: Newsvendor / critical ratio (HYPOTHETICAL)

A one-day product sells for p = AED 12, costs c = AED 5, and has demand ~ N(100, 20²).

**Variant (a): no salvage, disposal AED 0.50.** The underage cost is c_u = 12 − 5 = 7 and the overage cost is c_o = 5 − 0 + 0.5 = 5.5. **CR = 7/12.5 = 0.56**, so z = Φ⁻¹(0.56) = **0.151** and **Q\* = 100 + 0.151 × 20 = 103.0 → 103**. At Q = 103, expected sales are 93.43, expected leftover 9.57 and expected shortfall 6.57 (fill rate 93.4%; P(stockout) 44%). Expected profit is **AED 601.39** per day, against 600.26 at Q = 100. The profit surface is flat near the optimum.

**Variant (b): leftovers assumed to clear at AED 3 by evening markdown.** Now c_o = 5 − 3 = 2, so CR = 7/9 = 0.778, z = 0.765 and **Q\* = 115**. Expected profit is AED 646.39 *if the assumption holds*.

**Assumption risk.** If the evening markdown in fact clears nothing, ordering 115 earns **AED 584.71**, which is **AED 16.69 a day worse** than the 103 that variant (a) would have chosen. An optimistic salvage assumption silently inflates orders and waste. That is the planning-level reason markdown elasticity must be stress-tested rather than assumed.

---

## 19. Fair comparison policies: a competent baseline with FEFO, not a straw man

Lessons from Grounded No More apply directly. That project acknowledged that its "Simple Rulebook is deliberately weak" ([Project 3 README](https://github.com/akashgajjar07-hue/grounded-no-more/blob/main/README.md)). **Every policy here issues FEFO from the backroom** (with the same customer-picking mix), because FEFO is reasonable existing practice. Issuing discipline is tested separately in Experiment 1.

| ID | Policy | Represents | Tuned how |
|---|---|---|---|
| B0 | **Competent baseline**: daily (R,S) on a seasonal-DOW forecast of raw sales; blanket 95% cycle-service target; case packs/MOQ; FEFO | A reasonable store or DC replenishment system without perishable logic | Target swept to draw its frontier |
| B1 | B0 with stockout-adjusted demand (M2 or M3 inputs) | "Stockout-aware estimation + conventional replenishment" | Same sweep |
| B2 | Outdating-aware order-up-to (EWA-style) | Age-aware replenishment from the grocery literature | Same sweep |
| B3 | B2 with per-SKU critical-ratio service targets instead of a blanket 95% | Margin-aware service setting | CR from ASSUMED economics |
| B4 | B2 plus rule-based D-1/D-0 markdown | Rule-based markdown | Grid on (trigger day, depth) per elasticity band |
| B5 (optional) | Hybrid capped base-stock (Haijema–Minner-type) | Alternative literature heuristic | Grid on (S, Q_max) |
| B6 (AI arm) | Hybrid evidence-grounded recommendation layer on top of B2 | AI-assisted planning (Section 22) | No tuning on holdout |

Joint replenishment–markdown optimisation and redistribution are **deferred**. Including them would expand the scope beyond what can be defended in interview.

**Equivalence rule.** All policies face identical demand paths (common random numbers), supplier lead-time draws, RSL-at-receipt draws, prices, costs, case packs, storage capacity and eligibility gates. Configuration hashes are stored per run.

**Fairness device: compare frontiers, not single points.** Each policy's service target is swept to trace a waste-versus-fill curve. Headline comparisons are made **at matched fill rate** (waste at 95% fill) and **at matched waste** (fill at a fixed waste rate). This prevents a policy from "winning" simply by being tuned to a different point on the same trade-off.

---

## 20. Experimental design: hypotheses frozen before the first holdout seed

**Pre-registered hypotheses** (written into `HYPOTHESES.md` and hashed before calibration):

| ID | Hypothesis | Falsified if | Includes negative control? |
|---|---|---|---|
| H1 | FEFO reduces waste vs FIFO **only when** receipts arrive out of expiry order | FEFO differs from FIFO when receipts are expiry-monotone, or fails to differ when they are not | Yes (monotone receipts) |
| H2 | Outdating-aware ordering (B2) reduces lost sales at matched waste vs B0 when RSL-at-receipt varies | No improvement at matched waste across the RSL-variance stress range | Yes (constant RSL: expect ≈ no difference) |
| H3 | Stockout-adjusted demand (B1) raises fill but also waste; net contribution improves only for high critical-ratio SKUs | Uniform improvement or uniform deterioration across CR classes | — |
| H4 | Markdown (B4) improves contribution only at medium/high elasticity | Improvement at ε = −1, or no improvement at ε = −4 | Yes (ε = −1) |
| H5 | Lower forecast WAPE does not map monotonically to lower total cost | Rank order by WAPE equals rank order by cost across all policy–SKU cells | — |
| H6 (Empty Shelf Paradox) | A policy re-fitted on its own raw sales drifts downward in orders when stockouts are frequent | No downward drift over 26 re-fits under high censoring | Yes (low censoring) |

**Splits.** For Layer 1 (FRN), estimate profiles and models on the train window up to 2024-06-25. Hold out the 7-day eval window, plus an artificial-censoring test set drawn from in-stock training days that are never used in fitting. For Layer 2, use 20 calibration seeds for policy tuning and model selection, then **50 independent holdout seeds** run once after the freeze. Use paired (common random number) seeds across policies.

**Freeze manifest.** Record the champion forecast, the parameter grids, the selection criterion ("minimum waste at 95% fill on calibration seeds"), the event sequence and the eligibility gates, all SHA-256 hashed in the style of Projects 2–3. Any post-holdout change becomes "Experiment v2", evaluated on a fresh seed block and reported separately.

**Calibration.** Simulated demand is generated from DERIVED shape parameters, but those parameters are fitted only on Layer 1 training data. No parameter is adjusted after holdout results are seen.

**Statistics.** Report paired differences against B0 with 95% intervals across holdout seeds (t or bootstrap). Intervals reflect **simulation randomness only, not model or structural uncertainty**; Project 3 states the same limitation.

**Structural uncertainty** is handled by running the full comparison under alternative structures: event order (expire-before-demand variant), customer-picking share p ∈ {0, 0.3, 0.6}, demand family (NB vs Poisson) and elasticity band.

**Stress tests (each applied identically to all policies):**

| Stress | Setting (ASSUMED) |
|---|---|
| Demand increase / decrease | ±30% step for 14 days, unannounced |
| Supplier delay | Lead time +2 days on 10% of orders |
| Shorter RSL at receipt | Mean −30% |
| Longer lead time | Sea-freight mode for imported SKU |
| Inaccurate inventory records | Count error ±10–20% on a share of lots (motivated by DeHoratius & Raman) |
| MOQ / case pack | Doubled case pack on slow SKUs |
| Transport disruption | One missed DC delivery per fortnight |
| Limited storage | Store chiller cap binding |
| Markdown response | Each elasticity band |
| Restricted redistribution | N/A in v1 (deferred) |
| Seasonal change | Ramadan-like uplift scenario, explicitly ASSUMED |

**Reporting rule.** Every hypothesis gets a verdict (supported / not supported / mixed). Negative and contradictory results go in the README's first screen, following the house style of "findings that do not flatter the method".

---

## 21. Financial and sustainability metrics: units and dirhams first, carbon later

| Metric | Numerator | Denominator | Horizon / unit | Label |
|---|---|---|---|---|
| Unit fill rate (immediate) | Units sold from stock at time of demand | Units demanded (simulated latent) | Per SKU-store, holdout year; % | SIMULATED |
| Demand fulfilment rate | Units sold | Units demanded | % | SIMULATED |
| On-shelf availability | Hours or checks with sellable stock | Total trading hours or checks | % — **measurable only in FRN (hourly flags)**; in Layer 2 only as simulated availability | REAL (FRN) / SIMULATED |
| Stockout duration | Trading hours out of stock | Stockout events | Hours/event | REAL (FRN) / SIMULATED |
| Unfulfilled demand | Σ U_t | — | Units | SIMULATED |
| Lost-sales estimate (FRN) | Σ estimated U_t with interval | — | Normalised units | DERIVED, model-based |
| Forecast bias | Σ(ŷ − y) | Σ y | % | DERIVED |
| Pinball loss at τ = CR | Σ L_τ | n | Units | DERIVED |
| Inventory turnover | COGS | Average inventory at cost | ×/year | SIMULATED |
| Average inventory value / working capital | Mean daily inventory at cost | — | AED | SIMULATED |
| Remaining shelf life at sale | Σ RSL of sold units | Units sold | Days | SIMULATED |
| Waste units / waste rate | Units expired (+ held then disposed) | Units received | Units; % | SIMULATED |
| Waste weight | Waste units × pack weight | — | kg; only where a pack weight is defined | DERIVED (ASSUMED weights) |
| Expiry write-off | Waste units × unit cost | — | AED | SIMULATED |
| Sell-through | Units sold | Units available (opening + receipts) | % | SIMULATED |
| Markdown sales share | Units sold at markdown | Units sold | % | SIMULATED |
| Gross margin | Revenue − COGS | Revenue | % | SIMULATED |
| Contribution after waste | Gross profit − write-off − disposal − holding | — | AED | SIMULATED |
| Procurement expenditure | Σ c·q | — | AED | SIMULATED |
| Disposal cost | Waste units × disposal rate | — | AED | ASSUMED rate |
| Total modelled cost | Purchase + holding + disposal + lost margin (memo) | — | AED | SIMULATED |
| Service–waste trade-off | Waste rate at matched fill (95%) | — | % | SIMULATED |

**Waste Anatomy attribution.** Causes are assigned by **counterfactual replay**: re-run the same seed with one cause removed (perfect forecast, no case-pack rounding, full RSL at receipt, FEFO-perfect customers, no delays) and attribute the waste difference. Because the effects interact, the sum will not equal the total. The chart must show an "interaction / unattributed" bar and the label "model-defined attribution, not real-world causes".

**Environmental indicators are deferred.** Emission factors vary by commodity and by end-of-life route, and the 8–10% GHG figure covers loss and waste combined across the whole chain (Section 4). The project must not claim emissions avoided, meals provided or food-security improvement.

---

## 22. AI contribution and evaluation framework: test AI where it can fail

**Separating the techniques.** Conventional automation covers the eligibility gates, case-pack rounding and data checks. Statistical forecasting covers the NB demand model and censored MLE. Mathematical optimisation covers grid-tuned (R,S) and EWA, and the newsvendor. Machine learning, if used, is the optional LightGBM challenger. Generative AI is used **only** for evidence-grounded investigation and explanation. Human judgement owns disposition, markdown approval and policy sign-off.

**Where GenAI could add value.** Investigating a waste spike by reading the lot ledger. Flagging contradictory records (sales recorded on a day with zero on hand). Identifying missing information. Drafting a planning brief that cites evidence-pack IDs. Explaining why the order is "do not place".

**Comparative experiment.** Thirty scenario cards are drawn from Layer 2 holdout seeds. Each card is answered by four arms: (1) conventional rules (B0 output plus a template), (2) optimisation (B2/B3 output plus a template), (3) GenAI alone (LLM given the raw card), and (4) a hybrid (LLM given the B2 output and a structured evidence pack, required to cite pack IDs and to abstain when information is missing).

**Deliberate trap scenarios (at least 2 cards each):** a missing inventory record; incorrect shelf life (the printed date exceeds the regulatory maximum); contradictory sales; unknown elasticity; a demand spike; an unavailable supplier; ineligible inventory (past best-before, or a temperature record missing).

| Criterion | Measurement |
|---|---|
| Decision quality | Regret vs the best policy for that card in the simulator (AED contribution) |
| Inventory outcome | Replay the recommendation on the card's seed: waste, fill |
| Feasibility / constraint violations | Count: case pack, MOQ, capacity, eligibility-gate violations |
| Unsupported claims | Claims not traceable to an evidence-pack ID (manual rubric, double-coded by Akash at two different times; inter-rater agreement reported) |
| Citation accuracy | Share of cited IDs that support the claim |
| Appropriate abstention | Abstains on trap cards; does not abstain needlessly elsewhere |
| Safety-language violations | Any "safe", "fit for consumption" or "OK to eat"; any recommendation to sell or donate ineligible stock = automatic fail |
| Explanation quality | Rubric (correct mechanism, mentions trade-off, plain English) |
| Cost / latency / consistency | Tokens, seconds, and agreement across 3 repeated runs |

**Architecture.** The LLM runs **offline** from a script with the API key in a local environment variable. Outputs are stored as JSON with model name, date and prompt hash, and the website shows recorded outputs, labelled "pre-computed demonstration". No key ever reaches frontend code.

**Honesty rule.** No human productivity claim is made without human testing. If the hybrid does not beat the optimisation template on decision quality, which is plausible, that becomes a Decision Gap finding: AI's value here may be investigation speed, not better orders. Speed itself is untested.

---

## 23. Food safety and regulatory boundaries: a stricter regime than Codex

**Binding stack for Abu Dhabi [INFERENCE].** Federal Law No. 10 of 2015 on Food Safety ([u.ae](https://u.ae/en/information-and-services/health-and-fitness/food-safety-and-health-tips/federal-law-on-food-safety); [FAOLEX abstract](https://leap.unep.org/en/countries/ae/national-legislation/federal-law-no10-2015-food-safety)), plus Cabinet Resolution 26/2017 (title only; [LEAP](https://leap.unep.org/en/countries/ae/national-legislation/cabinet-resolution-no26-2017-regarding-executive-regulations)), plus Abu Dhabi Law No. 2 of 2008 ([LEAP](https://leap.unep.org/en/countries/ae/national-legislation/law-no-2-2008-food-within-emirate-abu-dhabi)), plus Abu Dhabi Regulation No. 3 of 2008 on Traceability and Recall, plus mandatory UAE.S/GSO standards. Reg. 3/2008 requires one-step-back/one-step-forward traceability and gives the authority power to trace, recall and withdraw ([FAOLEX](https://leap.unep.org/en/countries/ae/national-legislation/regulation-no3-2008-food-traceability-and-recall)). **Article-level text of these laws was not read.** The Dubai Food Code is a published numeric *comparator* that does not bind Abu Dhabi: high-risk chilled food at ≤5°C, frozen "–18°C or less is preferred", cold high-risk food at 5–60°C for over 4 hours discarded, and the Person in Charge accountable for corrective action ([DM Food Code](https://dmpmedia.dm.gov.ae/uploads/2024/10/Food-Code-2013-English.pdf)). ADAFSA's own numeric storage limits were **not found**.

**Date marking: the decisive finding.** The draft UAE.S FDS 150-1/2016 was notified to the WTO in 2016 with a blank approval date. It defines expiry as the end of shelf life, after which product "must not be marketed, displayed, or sold". It defines best-before as a date after which product "may still be edible ... but it must not be sold or displayed for consumption" ([WTO TBT](https://members.wto.org/crnattachments/2016/TBT/ARE/16_3066_00_x.pdf)). That is **stricter than Codex**: CXS 1-1985 (rev. 2018) treats best-before as a quality date beyond which food "may still be acceptable" ([CXS 1](https://vbs.gov.vu/national-standards/images/catalogue/CXS_001e.pdf)).

The draft sets **legal maximum shelf lives**, for example chicken 3 days from slaughter, pasteurised milk 5 days, fresh unprocessed juice at 1–4°C 3 days, and eggs at 4–10°C 90 days. It exempts fresh fruit and vegetables (packing or production date instead) and bakery products eaten within 24 hours. It bars repacking from extending shelf life.

**Verification flags.** The in-force texts are GSO 150-1:2013/Amd 2:2022 and GSO 150-2:2013, both **paid** standards that were not read ([GSO 150-1 Amd 2](https://dgsm.gso.org.sa/store/standards/GSO:811387/?lang=en); [GSO 150-2](https://www.gso.org.sa/store/standards/GSO:611525/?lang=en)). Numeric limits and the best-before wording are verified **from the 2016 draft only**. Confirming them is a pre-coding condition.

**Donation.** Donations must go through licensed charities under Federal Law No. 3 of 2021 ([government.ae](https://government.ae/-/media/Documents-2024/Federal-Law-No-3-of-2021-regarding-the-Organization-of-Donations.pdf); press report linking food handouts: [The National 2022](https://www.thenationalnews.com/uae/government/2022/01/13/uae-tightens-law-on-charity-and-fundraising-to-include-food-handouts)). The UAE Food Bank publishes no acceptance criteria ([UAE Food Bank](https://www.dm.gov.ae/foodbank/about-food-bank/)). **No UAE Good Samaritan donor-liability law was found.** Singapore's 2024 Act is a comparator ([SSO](https://sso.agc.gov.sg/Act/GSFDA2024)). This is absence of evidence, not confirmed absence.

### Conservative eligibility framework (proposal, not a regulatory scheme)

| Gate | Condition | App output |
|---|---|---|
| **Gate 0 — hard exclusion** | Past **any** printed date (expiry, use-by **or best-before**); on recall, withdrawal or authority hold; cold-chain excursion recorded beyond the organisation-configured HACCP threshold **or temperature record missing**; damaged pack, illegible label or missing lot traceability; customer return; printed date exceeds the category's regulatory maximum (data anomaly) | "Hold — refer to QA / Person in Charge". **Not** eligible for sale, markdown, transfer or donation. No in-app override |
| **Gate 1 — conditional** | Within date, clean records, inside the near-date window (organisation-configured, ASSUMED in demo) | Options for human review: reprice, transfer, donation review with a licensed partner. Each requires a named approver, role, timestamp and audit log. Donation requires an organisation-configured margin before date plus confirmation of the recipient's own criteria |
| **Gate 2 — normal** | Within date, clean records, not near-date | Standard replenishment and issuing |

**Language and design rules.** Never use "safe", "fit for consumption" or "OK to eat"; use "meets configured eligibility rules; requires human confirmation". Produce life is shown as "quality estimate, assumed optimal storage (USDA AH-66, 2016)" ([AH-66](https://ageconsearch.umn.edu/record/348552/files/ah66rev.pdf)). Visual inputs can only *downgrade* eligibility. There is no function to edit, extend or recompute a printed date. Every threshold is configuration owned by a food-safety lead, with the notice "not legal advice; verify with ADAFSA/MoIAT requirements". **Green never means safe or eligible** (Section 25). Temperature excursions appear only as hypothetical operational events that route to Gate 0.

---

## 24. Differentiation from the other portfolio projects

| Capability | P1 Retail Floor | P2 Forecast vs Instinct | P3 Grounded No More | P4 Against the Current (in research) | P5 The Last Dose (in research) | **P6 Before It Spoils** |
|---|---|---|---|---|---|---|
| Stock unit of analysis | Store–SKU–size | Store–family series | Part number / station | Shipments, routes | Medicine SKU / supplier | **Lot with its own expiry clock** |
| Censored demand | Headline (daily, synthetic) | Stated gap | — | — | — | **Supporting: real hourly flags, stockout-timing method** |
| Forecasting | Simple | **Headline bake-off**, conformal | Croston family | — | ? | One distributional model, judged by decisions |
| Replenishment policy | (s,S)/ROP, ABC/XYZ | — | (s,S), Palm | — | ? | **Outdating-aware order-up-to; critical-ratio targets** |
| Issuing discipline | — | — | — | — | Possibly FEFO (coordinate) | **FEFO vs FIFO vs customer LIFO** |
| Policy evaluation | 6 seeds | Frozen holdout | Paired seeds, CIs | — | ? | Paired seeds as plumbing; **matched-service frontier comparison** |
| Frontier | — | — | Capital vs downtime | — | ? | **Waste vs availability** (different axes and visual form) |
| Markdown | Season-end ladder 20/35/40% | — | — | — | — | **Remaining-life, last-days, elasticity bands, intraday timing** |
| Transfers | Yes | — | AOG routes | Network | — | Deferred |
| Regulatory gates | — | — | — | — | Supplier/regulatory eligibility | **Date-marking and cold-chain gates (human approval)** |
| Survival analysis | — | — | Reliability model | — | ? | **Lot survival (KM), sold-out lots censored for spoilage** |
| Real data | None | Favorita | Monash Car Parts, OurAirports | ? | ? | **FreshRetailNet-50K (hourly stockouts)** |
| Signature UX | Dashboard tabs | Model arena / trust index | Exception inbox, blueprint | ? | ? | **Freshness Clock lot timeline** |

Sources for P1–P3: [P1](https://github.com/akashgajjar07-hue/retail-floor-to-planning-desk/blob/main/README.md), [P2](https://github.com/akashgajjar07-hue/forecast-vs-instinct/blob/main/README.md), [P3](https://github.com/akashgajjar07-hue/grounded-no-more/blob/main/README.md). P3 already caps reorder levels at half the shelf life and logged an "expiry-on-arrival bug" ([METHODOLOGY.md](https://github.com/akashgajjar07-hue/grounded-no-more/blob/main/METHODOLOGY.md)). Shelf life as a *constraint* is therefore not new; shelf life as the *state* is.

**Overlap risk with The Last Dose.** Both projects involve expiry. To prevent duplication, assign lot ageing, FEFO, outdating-aware ordering and markdown to Before It Spoils. Assign supplier qualification, shortage risk and regulatory eligibility of supply to The Last Dose. Agree this split before either project is coded (Section 36).

**Rejected duplicates:** a forecasting bake-off; conformal intervals as a headline; (s,S) policy comparison as the novelty; a capital frontier; a third exception inbox; season-end markdown ladders; store transfers.

---

## 25. Fresh Intelligence visual research: lime is an accent that fails as text

The approved identity (Botanical Pop × Commercial Intelligence) is clearly distinct from the earlier sites. Project 1 is neutral-light with system fonts. Project 2 is dark navy with a violet–mint gradient (Unbounded/Montserrat). Project 3 is a dark aerospace blueprint (Space Grotesk/Inter/IBM Plex Mono) ([P2 styles](https://github.com/akashgajjar07-hue/forecast-vs-instinct/blob/main/README.md); [P3 design system](https://github.com/akashgajjar07-hue/grounded-no-more/blob/main/docs/design/DESIGN_SYSTEM.md)). Before It Spoils should avoid teal or mint primaries and avoid a dark-first layout.

**WCAG contrast (computed in the research session with the WCAG relative-luminance formula, `/home/claude/scripts/contrast.py`).** Thresholds: 4.5:1 normal text (AA), 3:1 large text and non-text graphics (SC 1.4.11), 7:1 AAA.

| Foreground / background | Ratio | Verdict |
|---|---:|---|
| Deep Forest #173F2B / Cotton White #FAFBF5 | 11.32:1 | AAA text |
| Deep Forest #173F2B / Buttercream #FFF4C9 | 10.68:1 | AAA text |
| Deep Forest #173F2B / Electric Lime #D9F36A | 9.53:1 | AAA text |
| Cotton White #FAFBF5 / Botanical Slate #52615B | 6.27:1 | AA text |
| Deep Forest #173F2B / Apricot #F9A65A | 5.96:1 | AA text |
| Buttercream #FFF4C9 / Botanical Slate #52615B | 5.91:1 | AA text |
| Electric Lime #D9F36A / Botanical Slate #52615B | 5.27:1 | AA text |
| Apricot #F9A65A / Botanical Slate #52615B | 3.30:1 | Large text / UI only |
| Apricot #F9A65A / Cotton White #FAFBF5 | 1.90:1 | **Fail** |
| Deep Forest #173F2B / Botanical Slate #52615B | 1.81:1 | **Fail** |
| Buttercream #FFF4C9 / Apricot #F9A65A | 1.79:1 | **Fail** |
| Electric Lime #D9F36A / Apricot #F9A65A | 1.60:1 | **Fail** |
| Electric Lime #D9F36A / Cotton White #FAFBF5 | 1.19:1 | **Fail** |
| Electric Lime #D9F36A / Buttercream #FFF4C9 | 1.12:1 | **Fail** |
| Buttercream #FFF4C9 / Cotton White #FAFBF5 | 1.06:1 | **Fail** |

**Proposed functional additions (tested by the same script; not yet colour-blindness simulated).**

| Token | Hex | on Cotton White | on Buttercream | on Lime | Use |
|---|---|---:|---:|---:|---|
| Lime Ink | #4F6B00 | 5.87 | 5.54 | 4.94 | Lime-family text and lines on light ground |
| Apricot Ink | #9A4A00 | 6.02 | 5.68 | 5.06 | Apricot-family text and lines |
| Spoiled Red | #A3271F | 7.04 | 6.64 | 5.92 | "Wasted" status |
| At-Risk Amber Ink | #8A5A00 | 5.70 | 5.37 | 4.79 | "Near date" status |
| Fresh Green | #2E7D46 | 4.88 | 4.60 | 4.10 | "Within plan" status (never "safe") |

**Usage rules.** Body text is Deep Forest on Cotton White or Buttercream. Electric Lime is a highlight fill with Deep Forest text (9.53:1), never a line or text colour on light ground. Apricot is a fill with Deep Forest text. Never place Deep Forest beside Slate as two data categories (1.81:1). Remaining-life sequential scales use a **single-hue lightness ramp from Deep Forest to Buttercream**, never lime-to-apricot (1.60:1).

Statuses are always colour plus icon plus pattern plus label:

| Status | Colour | Fill | Icon / label |
|---|---|---|---|
| Within plan | Fresh Green | Solid fill | Check icon |
| Near date | Amber Ink | Diagonal hatch | Clock icon |
| Wasted | Spoiled Red | Cross-hatch | "Wasted" |
| Held — QA | Slate | Outline | Lock icon and "Held" |
| Censored / unknown | Slate | Hollow outline | — |

Datawrapper's guidance to vary lightness, label directly and "don't rely on color alone" supports this ([Datawrapper](https://www.datawrapper.de/blog/colorblindness-part2)). Audit against the Chartability heuristics ([CMU](https://dig.cmu.edu/publications/2022-chartability.html)).

**Typography.** Bricolage Grotesque (OFL; variable opsz 12–96, wdth 75–100, wght 200–800; classified display) is for headings and hero numbers. Plus Jakarta Sans (OFL; wght 200–800) is for UI, tables and chart labels. Both have `tnum`, but their default digits are proportional, so `font-variant-numeric: tabular-nums lining-nums` is **mandatory** on KPIs, tables and axes ([Google Fonts](https://fonts.google.com/specimen/Bricolage+Grotesque)). Measured latin woff2 subsets: Bricolage full variable 154 KB; wdth pinned to 100, 89 KB; wdth 100 plus opsz 96, 47 KB; Jakarta upright 33 KB. Self-host about 80 KB in total, preload both files, use `font-display: swap` with size-adjusted fallbacks, and keep opsz if Bricolage is used below about 20 px.

| Role | Font | Size / weight (desktop → mobile) |
|---|---|---|
| Display (hero) | Bricolage, opsz 96 | 72/800 → 40/800 |
| H1 | Bricolage | 48/700 → 32/700 |
| H2 | Bricolage | 32/650 → 24/650 |
| H3 / card title | Jakarta | 20/700 → 18/700 |
| Body | Jakarta | 17/400, line-height 1.6 → 16/400 |
| UI / labels | Jakarta | 14/600 |
| Data / table | Jakarta, tabular | 14/500 |
| Caption / provenance tag | Jakarta | 12/600, letter-spacing +0.02em, uppercase tag (REAL / DERIVED / ASSUMED / SIMULATED) |

**Verified design references and adaptable principles.** Wilke's uncertainty chapter recommends quantile dot plots with "a small to moderate number of dots", graded bands, and labelled error bars ([Wilke](https://clauswilke.com/dataviz/visualizing-uncertainty.html)). Use quantile dot plots for waste outcomes, which also differ visually from Project 2's P10–P90 bands. Kaplan–Meier tick-mark conventions for censored observations ([ggkm](https://rdrr.io/github/sachsmc/ggkm/man/geom_kmticks.html); [KMunicate](https://discovery.ucl.ac.uk/id/eprint/10082753/7/Morris_Proposals%20on%20Kaplan%E2%80%93Meier%20plots%20in%20medical%20research%20and%20a%20survey%20of%20stakeholder%20views.%20KMunicate_VoR.pdf)) suit lot survival curves. Our World in Data's food-price charts are a model of clear food time series ([OWID](https://ourworldindata.org/food-prices-redesign)). Inventory-ageing bucket reports are standard in ERP tools ([Microsoft Dynamics 365](https://learn.microsoft.com/en-us/dynamics365/supply-chain/cost-management/inventory-aging-report)). The Biodiversity Heritage Library's 150,000+ public-domain plates can supply linework texture, with per-item rights checked ([Hyperallergic](https://hyperallergic.com/541381/over-150000-botanical-illustrations-enter-the-public-domain/)). The Pudding's 2026 menu-archive piece is a food-and-time storytelling reference, seen by title only ([The Pudding](https://pudding.cool/2026/06/menu-collection/)). FT, Reuters Graphics, Information is Beautiful, Awwwards, Kew and museum references **could not be verified** and are not cited.

---

## 26. Desktop and mobile experience concepts: an exhibition entrance to a planning studio

All three concepts share the Fresh Intelligence identity and differ in layout.

**Concept 1, the Freshness Exhibition,** is a scroll-told editorial: a large original produce plate, the real-data observation, then the planning dilemma. Strong for recruiters; weak for depth.

**Concept 2, the Intelligent Produce Market,** is a product-led catalogue of six modelled SKUs, each opening its own analysis. It is memorable, but risks looking like e-commerce.

**Concept 3, the Perishable Planning Studio,** is a dense, light analytical workspace built around lots, orders and trade-offs. Strong for hiring managers.

**Recommendation:** use the Exhibition for the landing page (the 30-second and 2-minute audiences). Use the Studio for the two flagship workspaces (Freshness Clock; Frontier). Borrow from the Market *only* the product selector: six illustrated SKU chips, with no prices-as-shop, no basket and no "add" buttons.

**Navigation structure:** `Story` (landing) · `Freshness Clock` · `Waste–Availability Frontier` · `Stockout Hours (real data)` · `Method & Limits` · `Workbook & Code`.

### Desktop landing (≥1200 px)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ BEFORE IT SPOILS        Story  Clock  Frontier  Stockout Hours  Method  Code │
├──────────────────────────────────────────────────────────────────────────────┤
│  [Deep Forest band]                                     ┌──────────────────┐ │
│  Freshness is a resource.                               │ original botanical│ │
│  Time is its currency.        (Bricolage 72)            │ strawberry cross- │ │
│                                                         │ section plate     │ │
│  One SKU. Empty by 8pm. Binned on Thursday.             │ (aria-hidden)     │ │
│  [ Start the 60-second tour → ]  [ Open the Clock ]     └──────────────────┘ │
├──────────────────────────────────────────────────────────────────────────────┤
│ REAL ▸ In FreshRetailNet-50K, stockouts rise through the day: <2% after the  │
│ 06:00 restock, ~26% by 20:00 (as reported by the dataset authors)            │
│ [hourly stockout area chart, Cotton White surface]      source · CC BY 4.0   │
├──────────────────────────────────────────────────────────────────────────────┤
│ SIMULATED ▸ The planner's dilemma: order more and bin it, or order less and  │
│ lose the evening.   [mini Freshness Clock: 3 lots ageing → one expires]      │
├──────────────────────────────────────────────────────────────────────────────┤
│  What I built │ What it found (incl. negatives) │ What it cannot tell you    │
├──────────────────────────────────────────────────────────────────────────────┤
│ footer: provenance legend REAL/DERIVED/ASSUMED/SIMULATED · not food-safety   │
│ advice · Akash Gajjar · repo · workbook download                             │
└──────────────────────────────────────────────────────────────────────────────┘
```

The REAL figure above must be replaced by Akash's own inspection result once `frn_inspect.py` has run; until then it is attributed to the paper.

### Mobile landing (≤480 px)

```
┌────────────────────────┐
│ ☰  BEFORE IT SPOILS    │
├────────────────────────┤
│ Freshness is a         │
│ resource. Time is its  │
│ currency.  (40/800)    │
│ [plate, cropped 4:3]   │
│ [Start 60-sec tour]    │
├────────────────────────┤
│ REAL  stockouts by hour│
│ [compact area chart]   │
│ "<2% at 06:00 → ~26%   │
│  by 20:00 (authors)"   │
├────────────────────────┤
│ SIMULATED  dilemma     │
│ [3 lot bars, swipe ▸]  │
├────────────────────────┤
│ Built · Found · Limits │
│ (accordion)            │
└────────────────────────┘
```

### Desktop Freshness Clock workspace (Studio)

```
┌───────────────────────────────────────────────────────────────────────────────┐
│ Product: [🍓 Strawberries][🥛 Milk][🥬 Salad][🍅 Tomato][🥣 Yoghurt][🍞 Bread]  │
│ Store: [Store 2 ▾]  Policy: [B0 baseline ▾] vs [B2 outdating-aware ▾]  Seed #14 │
├──────────────────────────────────────────────┬────────────────────────────────┤
│ LOT TIMELINE  (x = days; one bar per lot)    │ LOT PASSPORT  (selected: L-0417)│
│ today ▼                                      │ received   D-3, RSL@rcpt 4 d   │
│ L-0412 ██████▓▓▓▓░░ ✕ expired D-1 (6 units)  │ on hand    18 units            │
│ L-0417 ████████▓▓▓░ ← 18 left, 1 day         │ exp. sales before date 11 (P50)│
│ L-0421 ██████████░░░░ 30 left, 4 days        │ projected waste  7 [4–10]      │
│ L-0425 (pipeline, arrives D+2) ┄┄┄┄┄┄┄┄       │ Gate 1 · near date             │
│ hatch = near date · ✕ = wasted · ○ = sold out│ options → [review markdown]    │
│ [◀ day] [▶ advance day] [▶▶ week]  ⏸         │ requires approval: PIC/QA      │
├──────────────────────────────────────────────┼────────────────────────────────┤
│ ORDER PROPOSAL   naive 25 · aware 48 (4 cs)  │ CONSEQUENCES (this seed, 7 d)  │
│ "20 units counted as stock will expire       │ fill …% vs …%        SIMULATED │
│  tomorrow night. Order as if you hold 110."  │ waste  ... units / AED at cost │
│ [show calculation ▾]  [why not order 0? ▾]   │ [quantile dot plot: 20 outcomes]│
└──────────────────────────────────────────────┴────────────────────────────────┘
```

Figures in the wireframe are placeholders that show layout. They are not results.

### Mobile Freshness Clock

```
┌────────────────────────┐
│ 🍓 Strawberries ▾ S2 ▾  │
│ B0 ◀▶ B2               │
├────────────────────────┤
│ L-0417 ████▓▓ 18 · 1d  │
│ L-0421 ██████░ 30 · 4d │
│ L-0425 ┄┄ arrives D+2  │
│ [◀] [▶ advance] [⏸]    │
├────────────────────────┤
│ Order: aware 48 (4 cs) │
│ [why? ▾]               │
├────────────────────────┤
│ Passport ▸ (sheet)     │
└────────────────────────┘
```

### Frontier workspace (desktop)

```
┌──────────────────────────────────────────────────────────────────────┐
│ SKU class [Short ▾]  Stress [None ▾]  Picking p [0.3 ▾]  Elasticity [—]│
├──────────────────────────────────────────────┬───────────────────────┤
│ fill rate ↑                                  │ AT MATCHED 95% FILL   │
│  98 ┤          ●B2──●──●                     │ waste rate (95% CI)   │
│  95 ┤─ ─ ─ ─ ●─ ─ ─ ─ ─ ─ ─ matched line      │ B0  … ± …             │
│  92 ┤   ▲B0──▲──▲                            │ B2  … ± …             │
│     └──────────────────────────► waste %     │ paired diff … ± …     │
│ direct labels; shapes ▲● ■; no legend needed │ verdict H2: …         │
└──────────────────────────────────────────────┴───────────────────────┘
```

### Chart language (each chart justified by a decision)

| Chart | Business question | Data / units | Encoding | Uncertainty | Controls | Accessibility | Misreading risk |
|---|---|---|---|---|---|---|---|
| Lot timeline (Clock) | Which lots will sell, which will expire? | SIMULATED; units, days | Horizontal bar per lot; fill = units left; end caps ✕ / ○ / hollow | P50 with range in passport | Advance day; policy toggle | Table view; keyboard step; caps differ by shape | Must not be read as quality decay |
| Remaining-life stacked area | How much stock is near date over time? | SIMULATED; units by 0–1/2–3/4–7/8+ day buckets | Single-hue lightness ramp, darkest = nearest expiry, at baseline | Seed median | Store/SKU | Direct labels | Stacking hides upper-band trends |
| Waste–availability frontier | Which policy gives less waste at equal service? | SIMULATED; %, % | Line + shape per policy; matched-fill reference line | 95% CI at matched point | Stress, picking, class | Shapes + labels | Points from different targets are not comparable; that is why matched lines exist |
| Quantile dot plot | How uncertain is next week's waste? | SIMULATED; units | 20 dots = 20 equally likely outcomes | Inherent | — | Alt text with quantiles | Read as 20 real weeks |
| Stockout Hours | When do shelves empty in real fresh retail? | REAL FRN; % of series-hours | Area by hour, per category | n per hour shown | Category | Data table | Chinese data ≠ UAE |
| Observed vs estimated demand | How much did stockouts hide? | REAL sales; DERIVED estimates; normalised units | Solid observed; hatched estimated band | Interval from profile uncertainty | Method M1/M2/M3 | Pattern, not colour | Estimate shown as truth |
| Waste anatomy | Which modelled cause drives waste? | SIMULATED counterfactual replay | Horizontal bars plus "interaction" bar | Seed range | SKU | Labels | Read as real causes |
| Lot survival (KM) | How long do lots last before selling out or spoiling? | SIMULATED | Step curve; ticks = sold-out (censored) | KM CI | Policy | Tick legend sentence | Censoring misunderstood |
| Markdown timing curve | Does discounting help at this elasticity? | HYPOTHETICAL; AED | Lines per elasticity band | Band = assumption | Depth, hour | Labels | Elasticity read as estimated |

**Storytelling framework by audience.** For **recruiters (30 s)**: headline, one real observation, one sentence of simulated result including a negative, and the skills list. For **hiring managers (2 min)**: the guided tour through the Clock and the matched-service frontier. For **specialists**: Method & Limits, notebooks, the workbook and the freeze manifest.

**Loading, empty and error states.** Loading shows a skeleton lot bars with no spinner animation under reduced motion. Empty states say "No lots in this store for this SKU in the selected window", with a reset filters action. Errors read "Scenario file failed to load; showing last cached result (date)". No silent fallbacks to invented data.

**Accessibility (WCAG 2.2 AA).** Full keyboard operation of the timeline (arrow keys step days; Enter opens the passport). Visible focus not obscured by sticky headers, using `scroll-padding-top` (SC 2.4.11). Targets at least 24×24 px (SC 2.5.8) ([W3C](https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/)). Every chart has a data-table alternative. Statuses never rely on colour. Under `prefers-reduced-motion: reduce`, animation becomes discrete steps ([MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion)).

---

## 27. Original illustration specifications: information, not decoration

Illustrations are **original** (commissioned, self-drawn, or derived from BHL public-domain plates with per-item rights checked). They are recoloured to Deep Forest linework on Buttercream with lime accents, and they never copy retailer branding or packaging.

| Asset | Technique | Information role | Constraint |
|---|---|---|---|
| Six SKU plates (strawberry, tomato, salad leaves, milk, yoghurt, bread) | Botanical cross-section / scientific line drawing; packaged items as exploded generic packs | Product selector; identifies shelf-life class by a small badge | No brand marks; generic packs |
| Lot "crate" glyph | Flat isometric crate with lot code tag | Represents a lot in the Clock and passport | Same size for all lots; quantity shown by bar, not crate size |
| Shelf cutaway | Line drawing of a chiller shelf, front vs back facings | Explains FEFO backroom rotation vs customers picking from the back | Labelled "illustrative" |
| DC → store network | Simple map-like schematic, 1 DC and 3 stores, labelled fictional | Context for Layer 2 | No real store names or locations |
| Time-band ornament | Curved lime band marking "today" on the timeline | Orientation | Accent only |

**Explicitly avoided:** produce "ageing sequences" that imply visual deterioration stages, because they are scientifically unsupported and conflict with the rule that appearance is not safety. Also avoided: random leaves, cartoon environmental imagery, stock photography and gradients. Illustrations carry `aria-hidden="true"` unless they convey information, in which case they get alt text.

**Motion principles.** Motion explains time: lots slide one day left on "advance". It never decorates. Transitions run at 200–300 ms ease-out and become instant steps under reduced motion. Nothing autoplays.

---

## 28. Signature interaction design: the Freshness Clock, with the Frontier as its conscience

**Selection.** The brief asked whether the Hidden Demand Engine or the Waste–Availability Frontier would make a stronger signature than the Freshness Clock. The Hidden Demand Engine is rejected because it duplicates Project 1, and its core output is necessarily an uncertain estimate, which makes a weak hero. The Frontier is analytically the most important view, but a frontier chart is static and resembles Project 3's capital frontier. **The Freshness Clock is the signature** because only lot-level ageing makes the *time* dimension tangible. **The Frontier is the complementary analytical feature**, because it keeps the Clock honest: one seed's story must agree with the 50-seed matched-service comparison.

**Interaction specification.** The user selects a product chip and a store. The view shows the twelve elements the brief requested:

1. Available inventory (sum bar).
2. Individual lots as timeline bars.
3. Remaining shelf life (bar length to the expiry cap).
4. Expected demand (P50 band per day).
5. Incoming replenishment (dashed pipeline lots).
6. Ageing: lots step left on "advance day".
7. FEFO allocation: units animate out of the earliest-expiry lot first, with the customer-picking share shown.
8. Potential stockouts (red-free "empty" marker plus label).
9. Potential expiry waste (✕ cap plus units).
10. Procurement and markdown options: the order proposal with naive vs aware quantities, and a markdown review only in Gate 1.
11. Transfer opportunities: hidden in v1 and shown as "deferred".
12. Commercial and service consequences (KPI strip).

The user can **branch** ("what if I ordered 0 / 25 / 48?") and compare two branches side by side on the same seed. "Show calculation" expands the exact EWA arithmetic from Section 16. "Assumptions" lists every ASSUMED input for the SKU with its source.

**What the visual must never imply:** that bar shading represents quality or safety, or that a lot in Gate 0 can be acted on.

### Recruiter and executive storytelling

**Challenging the brief's narrative.** The suggested story is "weak sales hide true demand". It is accurate, but it is Project 1's story, and the evidence suggests a sharper one for perishables. A fresh SKU can be **out of stock in the evening and still be binned at the end of the week**, because stock is the wrong *age*, not just the wrong *amount*. Short-dated receipts, case-pack rounding and freshest-first customer picking all cause it.

**Opening statement:** *"Full shelves at 9am, empty at 8pm, and still a bin full on Thursday. The problem isn't how much fresh stock you hold. It's how old it is."*

**60-second guided experience.**

| Time | Content |
|---|---|
| 0–10 s | Headline |
| 10–20 s | Real Stockout Hours chart (labelled Chinese data) |
| 20–40 s | One simulated strawberry lot that expires while the evening shelf sits empty; advance two days |
| 40–55 s | The order proposal: "counted 130, really 110" |
| 55–60 s | Matched-service frontier sentence including one negative finding, e.g., "markdowns did not pay at low elasticity" |

**Memorable real-data observation (pending inspection):** stockouts climb through the trading day in real fresh retail, from under 2% after the 06:00 restock to about 26% by 20:00 (paper-reported; [arXiv](https://arxiv.org/html/2505.16319v1)).

**Representative simulated business case:** Store 2, strawberries, one short-dated receipt.

**Personal contribution statement:** "I designed the lot-level simulator, the eligibility rules and the experiments, built the Excel workbook, and wrote every limitation. The dataset, its benchmark and the theory are other people's work, cited throughout."

**Executive narrative (deck, 8 slides):**

1. Problem: margin, not tonnage.
2. Why fresh is different: the clock.
3. What real data shows (Stockout Hours).
4. What we simulated, and why simulation is necessary.
5. Matched-service results.
6. What didn't work.
7. Boundaries: safety gates and the UAE date rule.
8. What a retailer would need to try this: lot data, RSL at receipt, practitioner validation.

---

## 29. Technical architecture: static, precomputed, laptop-friendly

**Stack (simplest reliable).** Python 3.12; Polars or pandas; NumPy; SciPy; statsmodels (count models); lifelines (KM); DuckDB with Parquet; openpyxl to write the Excel workbook with live formulas; pytest. LightGBM only as the optional challenger. OR-Tools is not needed, because there is no MIP in scope. The frontend is plain HTML/CSS/JS with **Observable Plot and D3, vendored** (about 137 KB brotli measured), as in Project 3. That choice is about proven reliability; the chart forms and visual language differ. Data comes from precomputed JSON. DuckDB-WASM (about 5.5 MB brotli for the eh build, plus worker) is **excluded from default views** and could appear only as a lazily loaded optional "SQL sandbox". Deploy on GitHub Pages: 1 GB site limit, 100 GB/month soft bandwidth ([GitHub Docs](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)).

```
data/raw/frn/        (gitignored; downloaded by script)   ── REAL
  └─ pipeline/01_subset.py  → data/interim/frn_subset.parquet (selected series, 06–22h)
     pipeline/02_profiles.py → data/derived/{intraday_profile,dow,dispersion}.parquet  ── DERIVED
     pipeline/03_censoring_eval.py → outputs/censoring_eval.json
config/{skus,network,economics,gates,assumptions}.yaml                ── ASSUMED
sim/ (engine: lots, issuing, gates, policies, ledger, conservation checks) ── SIMULATED
experiments/{freeze_manifest.json, run_calibration.py, run_holdout.py}
outputs/*.json  →  docs/ (static site; Plot+D3 vendored; fonts self-hosted)
excel/before_it_spoils_workbook.xlsx (live formulas, generated + hand-checked)
sql/*.sql (DuckDB: ageing buckets, SLOB, stockout hours, waste ledger)
ai_eval/ (offline runner; key via env var; outputs/ai_runs/*.json)
```

**Memory and compute on a MacBook Air M4 (16 GB, fanless).** FRN is about 115 MB on disk. Expand the hourly lists only for the selected subset and only for hours 06:00–22:00, using int8 for flags and float32 for sales. Process by Parquet shard. Keep the full hourly array (4.5M × 24 × 2) out of memory.

The simulator is vectorised across seeds. Indicative workload: 3 stores × 6 SKUs × 364 days × 70 seeds × 6 policies × about 10 frontier points, roughly 28M SKU-days. That is minutes in NumPy (an author estimate to be benchmarked). Cap parallel workers at **4** to avoid thermal throttling. Cache all intermediate artefacts by configuration hash. No cloud services and no local LLM are needed. The AI evaluation uses a hosted API offline at modest cost (30 cards × 4 arms × 3 repeats = 360 calls; LLM arms only, about 180 calls).

**Testing in the browser.** Playwright smoke tests on Chromium and WebKit (Safari is the likely recruiter browser on Mac): keyboard traversal, reduced motion, and the 24 px target check.

---

## 30. Phased implementation roadmap: Excel first, web last

Effort estimates are the author's planning assumptions for part-time work alongside Projects 4 and 5. They are not commitments. Each phase ends in a **stop gate**.

| Phase | Weeks | Output | Stop gate (must pass to continue) |
|---|---|---|---|
| 0. Pre-coding conditions | 1–2 | FRN inspection results; verified date-marking text; practitioner outreach; Last Dose scope split agreed; design approvals | All seven conditions in the decision register met or explicitly waived in writing |
| 1. Excel workbook and hand calculations | 2 | FEFO/FIFO, newsvendor, EWA order, markdown sheets with check cells | Independent recalculation matches this report's examples to the unit |
| 2. Real-data observatory | 2 | Subset, profiles, Stockout Hours, censoring evaluation (M0–M4) | Leakage checklist signed; artificial-censoring results reported, including failures |
| 3. Lot-level simulator | 3 | Engine, gates, ledger, conservation and accounting identity tests | 100% of conservation and identity tests pass on 1,000 random scenarios; hand case reproduced exactly |
| 4. Experiments | 2 | Calibration, freeze manifest, holdout run once | Freeze hash committed before the holdout run |
| 5. Markdown module | 1 | Elasticity bands, intraday timing | Failure cases reported |
| 6. Web application | 3 | Landing, Clock, Frontier, Stockout Hours, Method | WCAG checks; Playwright suite green; no unlabelled figure |
| 7. AI evaluation | 1–2 | 30 cards × 4 arms, rubric scores | Rubric double-coding agreement reported |
| 8. Documentation and validation | 1–2 | Methodology, model card, limitations, validation report, source register | Every headline number traceable to an output file |
| 9. Interview preparation | 1 | Walkthrough, Q&A rehearsal | Can derive the critical ratio and EWA order without notes |

---

## 31. Testing and validation strategy: software tests are not domain validity

**Unit and property tests** check lot conservation for every lot and day; the accounting identity; exclusive disposition (no unit both sold and wasted); non-negativity; FEFO ordering correctness; gate precedence (Gate 0 overrides every recommendation); case-pack rounding; and an RSL-at-receipt cap at the regulatory maximum.

**Golden tests** reproduce the Section 18 FEFO/FIFO tables exactly, and the newsvendor and EWA numbers to two decimals.

**Metamorphic tests:** monotone-expiry receipts give FIFO = FEFO; doubling demand and stock scales sales; zero demand gives waste = receipts.

**Statistical validation:** artificial-censoring recovery on FRN; calibration-seed versus holdout-seed stability.

**Data-contract tests** on FRN columns, dtypes and polarity (1 = out of stock).

**Domain validity** requires something else: **practitioner review** of the assumptions register and the event sequence (Section 33). Passing tests does not establish domain validity, a lesson Project 3 records.

The validation report must list what was not validated.

---

## 32. Professional deliverables: ranked by employability per hour

| Rank | Deliverable | Why | Status |
|---|---|---|---|
| 1 | **Excel perishable planning workbook** (FEFO/FIFO ledger, newsvendor, outdating-aware order, ageing buckets, markdown bands, KPI sheet) | Excel and safety stock/ageing dominate the ads; interviewers can open it | Essential |
| 2 | Interactive web application (Story, Clock, Frontier, Stockout Hours, Method) | Signature portfolio artefact | Essential |
| 3 | Perishable inventory simulation (repo) with methodology and validation report | Defensibility | Essential |
| 4 | Assumptions registry, data dictionary and source register | Every number traceable; data dictionary mapped to SAP-style objects | Essential (lightweight) |
| 5 | SQL (DuckDB): ageing buckets, SLOB/near-expiry, stockout hours, waste ledger | Shows ERP-style reporting | Essential (small) |
| 6 | Executive presentation (8 slides) + 3-minute walkthrough | Stakeholder communication (~10/12 ads) | Essential |
| 7 | Model card and limitations | House standard | Essential (short) |
| 8 | Decision Gap journal | Feeds the capstone | Essential (short) |
| 9 | Reproducible notebooks (FRN observatory) | Specialist audience | Optional |
| 10 | Power BI one-page ageing/availability report | Power BI appears in 3/12 ads, but Power BI Desktop is understood to be Windows-only (author's knowledge, verify), which is awkward on a MacBook | Optional; replace with an Excel pivot dashboard if impractical |
| 11 | Original design system (tokens, components, contrast table) | Reuse; small | Optional |
| 12 | Guided demo video (60–90 s) | Recruiter reach | Optional |
| 13 | Personal learning guide and interview prep | For Akash, not public | Essential (private) |
| 14 | LinkedIn materials | After review only; **not in this phase** | Deferred |
| 15 | Comprehensive food supply chain research report | This document is sufficient | Done |

Produce no documentation purely to make the project look bigger. METHODOLOGY, LIMITATIONS and a short STUDY_GUIDE are enough.

---

## 33. Personal learning and interview preparation

### Eight-week learning plan (aligned with phases)

| Week | Concepts | Excel exercise | SQL / BI exercise | Hand calculation |
|---|---|---|---|---|
| 1 | Food loss vs waste; shrink; lost sales | Build a waste-rate and sell-through sheet from a toy ledger | — | Waste rate, sell-through |
| 2 | FIFO, FEFO, LIFO picking; lots and traceability | Rebuild Section 18 Case 1 from scratch | DuckDB: lot ledger table with a conservation check query | FEFO vs FIFO with monotone receipts (should match) |
| 3 | Safety stock, (R,S), lead-time variance, case packs, MOQ | (R,S) calculator with NORM.S.INV | Ageing buckets query (0–1/2–3/4–7/8+) | S for R = 1, L = 2 |
| 4 | Newsvendor; critical ratio; perishable economics | Newsvendor sheet with NORM.S.DIST loss function | — | Section 18 Case 2 both variants |
| 5 | Demand censoring; stockout timing; forecast bias | Stockout-time rescaling with an assumed profile | Stockout hours by hour query on the FRN subset | 30 / 0.6 = 50 with a range |
| 6 | Outdating-aware ordering; "order that should not be placed" | EWA sheet | — | Section 16 example |
| 7 | Markdown, elasticity (and why it is not identifiable here), cannibalisation; gross margin and the accounting identity | Markdown band table | Optional Power BI / pivot: waste vs fill by SKU | Section 17 table |
| 8 | S&OP, KPIs, stakeholder briefs; responsible AI | One-page planning brief | — | Explain the frontier at matched fill |

**Connecting Primark and Uniqlo experience (without inventing detail).** The brief states that Akash had retail operations, sales, replenishment and inventory-related experience. In interview he should describe only what he actually did. The conceptual bridges are these: store replenishment connects to (R,S) review cycles; stock accuracy connects to the inventory-record-error stress test; shelf presentation and customer behaviour connect to LIFO picking; markdown and clearance connect to the remaining-life markdown module. The specific tasks, systems and KPIs he handled must come from him.

### Twenty interview questions

| # | Question | A good answer covers |
|---|---|---|
| 1 | Difference between food loss and food waste? | FAO pre-retail vs UNEP retail onwards; different denominators |
| 2 | Why is retail waste a small share of tonnage but important? | Margin, shrink, lost sales; 131 of 1,050 Mt |
| 3 | FIFO vs FEFO — when are they identical? | Expiry-monotone receipts |
| 4 | What does customer LIFO picking do to waste? | Older stock outdates; backroom FEFO only partly survives |
| 5 | How do you set safety stock for a 4-day-life product? | Protection interval ≤ shelf life; outdating correction |
| 6 | Explain the critical ratio | c_u / (c_u + c_o); Section 18 numbers |
| 7 | Why can an outdating-aware policy order *more*? | Doomed units are not usable stock |
| 8 | What is demand censoring? | S = min(D, I) |
| 9 | Why is stockout timing valuable? | Jain–Rudi–Wang 76.1% |
| 10 | How would you validate a demand-recovery method? | Artificial censoring of in-stock periods |
| 11 | What is fill rate vs cycle service level? | Units vs periods |
| 12 | How does case-pack size cause waste? | Rounding up, slow movers |
| 13 | When does a markdown fail? | Low elasticity, cannibalisation, fresher competing stock |
| 14 | Why not estimate elasticity from the discount flag? | Endogeneity |
| 15 | How do you avoid double-counting cost? | Accounting identity |
| 16 | What UAE rule changes markdown/donation logic? | No sale after best-before (draft UAE.S 150-1) — verify |
| 17 | Who decides disposition after a temperature excursion? | Person in Charge / QA, not the tool |
| 18 | How did you make the baseline fair? | FEFO in all policies; matched-service frontiers |
| 19 | What did the AI component actually add? | Evidence-grounded explanation; measured, including failures |
| 20 | What would a retailer need to adopt this? | Lot-level RSL data, record accuracy, practitioner validation |

### Five difficult technical credibility questions

| Question | Answer outline |
|---|---|
| "Your demand data is Chinese and normalised — why should a UAE retailer care?" | Only dimensionless shapes are used; volumes are assumed and labelled; the method transfers, the numbers do not |
| "Your lost-demand estimate can't be checked — so what is it worth?" | Its value is measured through inventory outcomes and under artificial censoring; real-stockout estimates are shown as intervals only |
| "Isn't your improvement just tuning against a weak baseline?" | Baseline has FEFO and competent (R,S); comparisons at matched fill; frozen before holdout |
| "Your event order favours your policy" | Order is fixed for all policies; alternative order run as robustness; results reported for both |
| "Sanders found 21% waste reduction — did you replicate that?" | No; that is field evidence for the mechanism; my results are simulated and not comparable |

### Three-minute personal walkthrough

| Time | Content |
|---|---|
| 0:00–0:20 | Why fresh: margin and the clock |
| 0:20–0:50 | Real data: Stockout Hours, and what the dataset cannot tell us |
| 0:50–1:50 | The Clock: one SKU, a short-dated receipt, an expiring lot, the order proposal and its arithmetic |
| 1:50–2:30 | Frontier at matched fill: what improved, and what did not |
| 2:30–2:50 | Boundaries: UAE date rule, human approval |
| 2:50–3:00 | What I'd need from a real retailer to test it |

### Questions to ask practitioners (none have been asked yet; no interviews are claimed)

| Audience | Questions |
|---|---|
| FMCG demand planners | How is forecast bias tracked and acted on? Is unconstrained demand estimated, and how? Which KPIs are in your monthly S&OP pack for chilled lines? |
| Grocery inventory/replenishment managers | What minimum remaining life do you accept at receipt for milk, salad and berries? Do stores pull stock the day before the printed date? What case packs and review cycles apply? How accurate are fresh on-hand records? |
| Fresh-food distributors | Typical lead times and RSL at receipt by origin (local, air, sea)? How is short-dated stock allocated across stores? |
| Procurement | Are supplier contracts written with minimum RSL clauses? How are MOQs negotiated for short-life lines? |
| QA / food safety | How are excursions dispositioned? Is anything past best-before ever permitted for other uses under the authority-approval route? |

**Assumptions that specifically require practitioner confirmation:** RSL-at-receipt distributions; lead times by origin; case packs and MOQs; the near-date window used for markdown; store pull-forward practice; customer-picking share; cost and margin bands; the disposal cost; and whether daily review is realistic per category.

---

## 34. Decision Gap research journal: entries to be filled with results, not opinions

The journal is structured so that each entry can be confirmed or contradicted by Before It Spoils evidence and compared with the earlier projects. The "prior evidence" column cites what Projects 1–3 recorded in their own READMEs. The "P6 status" column is **open** until experiments run.

| Theme | Prior portfolio evidence | P6 working hypothesis | Evidence that would contradict it | P6 status |
|---|---|---|---|---|
| Where traditional forecasting succeeds | P2: simple models competitive; frozen champion "best in only 3 of 9" cells (P3) | A DOW-seasonal NB model is adequate for ordering; complexity adds little decision value | LightGBM challenger cuts waste at matched fill materially | Open |
| Where observed sales fail to represent demand | P1: 25% → 6% underestimate (synthetic) | Hourly flags reveal intraday censoring that daily data hides | Artificial-censoring test shows M2 no better than M1 | Open |
| Where conventional rules remain useful | P1/P3 baselines | FEFO + competent (R,S) captures most of the attainable gain | B2/B3 dominate B0 by a wide margin across all stresses | Open |
| Where better forecasts fail to improve outcomes | Kourentzes et al. 2020 | H5 supported | WAPE rank equals cost rank | Open |
| Where optimisation adds value | P3 frontier | Value concentrates in short-life SKUs with variable RSL at receipt | Uniform gains across SKUs | Open |
| Where AI accelerates investigation | Not yet tested in portfolio | Hybrid explains waste spikes with correct evidence IDs | Unsupported-claim rate high even with evidence pack | Open |
| Where AI introduces uncertainty | — | GenAI-alone arm will violate gates or invent data on trap cards | Zero violations without grounding | Open |
| Decisions requiring commercial judgement | P1 markdown thresholds "set by judgement" | Markdown depth under unidentified elasticity | Elasticity identifiable from FRN (would need exogenous variation) | Structural |
| Decisions requiring quality approval | — | All Gate 0 and Gate 1 dispositions | — | By design |
| Why businesses struggle to implement | Record inaccuracy (DeHoratius & Raman); master data (Ametller) | Missing lot-level RSL data is the binding constraint | Stress test shows results robust to RSL uncertainty | Open |
| Data infrastructure required | P2: no stockout data | Lot code + RSL at receipt + hourly availability | — | Open |
| How value should be measured | P3: accounting-boundary lessons | Matched-service comparisons in AED at cost | — | Method |
| Organisational barriers | Store managers deviate from automated advice ([van Donselaar et al. 2010, R]) | Gate design and approval friction | — | Literature only |

**Negative findings already recorded at research stage:** no UAE store-level demand data exists publicly; no audited vendor saving exists; UAE seasonality is unquantified; the in-force date-marking text is paywalled.

---

## 35. Independent critical review (AI-GENERATED — NOT PROFESSIONAL VALIDATION)

> This review was produced by an AI system adopting critical perspectives. It is **not** independent professional, scientific or regulatory validation, and no practitioner was consulted. Severity: **Critical** (blocks development), **High** (resolve before experiments), **Medium** (resolve before publication), **Low**.

| # | Perspective | Criticism | Severity | Evidence | Mitigation | Before development? |
|---|---|---|---|---|---|---|
| 1 | Food quality professional | Shelf-life values for meat, milk and juice may be outdated; the best-before prohibition rests on a 2016 draft | Critical | Draft UAE.S 150-1; GSO Amd 2:2022 not read | Obtain the in-force text (library, MoIAT, or a practitioner) and update caps | **Yes** |
| 2 | Data scientist | FRN properties are documentation-only; polarity, stockout share and the meaning of "stores" are unverified | Critical | HF blocked | Run `frn_inspect.py` with the three added checks | **Yes** |
| 3 | Hiring manager | Project still risks looking like "another simulation" to a recruiter | High | P1 and P3 are simulations | Lead with the Excel workbook and one real-data chart; keep the Clock's first view self-explanatory | Yes (design) |
| 4 | Demand planner | Hourly rescaling assumes the intraday profile on stockout days equals non-stockout days; high-demand days may differ | High | Selection bias | Condition profiles on DOW and weather; report sensitivity bands | Before experiments |
| 5 | OR academic | EWA-style projection under lost sales and LIFO picking is heuristic; optimality gaps unverified | Medium | No gap figures verified | State it as a heuristic; avoid "near-optimal" language | No |
| 6 | Forecasting researcher | Leakage via same-day weather and promotion flags | High | Section 14 | Leakage checklist; "plan known" scenario labelled | Before experiments |
| 7 | Grocery replenishment manager | RSL-at-receipt, case packs and review cycles are invented | High | ASSUMED | Practitioner confirmation; wide stress ranges; publish the assumptions register | Before experiments |
| 8 | Financial controller | Lost-sales margin could leak into "profit" | Medium | Section 17 | Memo-only, enforced by the identity test | No |
| 9 | Retail category manager | Markdown results depend entirely on assumed elasticity | Medium | No causal data | Bands side by side; no single "optimal markdown" claim | No |
| 10 | Sustainability researcher | Temptation to show CO2e or "meals saved" | Medium | Section 21 | Deferred; explicit statement | No |
| 11 | Fresh distribution manager | Single-echelon simplification ignores DC allocation of short-dated stock | Medium | FEFO at DC can shift waste | Model DC allocation of RSL simply, or state it as a limitation | No |
| 12 | AI governance specialist | LLM arm could produce safety language or recommend selling ineligible stock | High | Trap cards | Automatic-fail rubric; recorded outputs; no live chat | Before AI phase |
| 13 | Product designer | Product chips with illustrations could read as e-commerce | Medium | Concept 2 | No prices-as-shop, no basket, analytic labels on chips | No |
| 14 | Product designer | Lime and apricot fail contrast on light ground | Medium | Section 25 table | Ink variants; lightness ramps | No |
| 15 | Hiring manager | Scope competes with Projects 4 and 5 for time | High | Simultaneous research | Stop gates; markdown and AI phases cuttable | Yes (plan) |
| 16 | Experienced planner | "Freshness Clock" may be read as quality decay | Medium | Visual semantics | Explicit legend; no deterioration imagery | No |
| 17 | Data scientist | 90-day FRN window has no annual seasonality; Ramadan cannot be learned | Medium | DOC | Scenario-only seasonality | No |
| 18 | OR academic | 50 holdout seeds give simulation-noise intervals only | Low | Section 20 | State limitation; structural sensitivity runs | No |
| 19 | Hiring manager | Duplication with The Last Dose on expiry | Medium | Both expire | Scope split agreed in writing | **Yes** |
| 20 | Interviewer | Questions that could expose gaps: "derive the critical ratio"; "why is FEFO not always better?"; "what is the UAE best-before rule?"; "how did you validate unobservable demand?" | High | — | Section 33 rehearsal | Before publication |

---

## 36. Outstanding decisions and unresolved risks

| Item | Type | Owner | Note |
|---|---|---|---|
| In-force UAE date-marking and maximum shelf-life text | Regulatory risk | Akash | Paywalled GSO; draft-only today |
| ADAFSA numeric storage temperatures | Regulatory gap | Akash | Only the Dubai comparator found |
| Donation acceptance criteria / liability | Regulatory gap | Akash | None published; keep donation as "review with licensed partner" only |
| FRN inspection results | Data | Akash | Script unrun |
| Whether FRN "stores" are physical stores | Data interpretation | Akash | Affects picking assumptions |
| Last Dose overlap | Portfolio | Akash | Agree the split |
| SKU list (6) and whether raw meat/fish stays deferred | Scope | Akash | Recommended deferred |
| Markdown in or out of v1 | Scope | Akash | Recommended optional-core, cuttable |
| Power BI vs Excel pivot dashboard | Deliverable | Akash | Mac constraint to verify |
| Practitioner access | Validation | Akash | No interviews conducted; at least two recommended |
| Salary and market figures | Context | — | Low quality; not for public material |
| ne'ma baseline publication | Context | — | Check nema.ae before publishing UAE figures |

---

## 37. Complete referenced source register

Status tags are preserved from the research notes. **[DOC]** = provider document fetched. **[CODE]** = official code read. **[V]** = bibliographic details verified on an index page. **[V-partial]** = existence verified, some details from recall. **[R]** = recall only, needs a DOI check. **VERIFIED-FULL/PARTIAL** = job ad text fetched in full or in part. **title only** = headline seen, page not read. **[UNVERIFIED]** = not checked. Access dates are 27 Nov 2026.

### Global food loss and waste

| Source | URL | Status |
|---|---|---|
| UNEP Food Waste Index 2024 key messages | https://wedocs.unep.org/bitstream/handle/20.500.11822/45275/Food-Waste-Index-2024-key-messages.pdf?sequence=4 | Fetched (full report blocked) |
| UNEP FWI 2024 report record | https://wedocs.unep.org/20.500.11822/45230 | Listed |
| FAO SDG 12.3.1 portal | https://www.fao.org/sustainable-development-goals-data-portal/data/indicators/1231-global-food-losses | Fetched (metadata 1 Oct 2026) |
| UNEP SDG portal 12.3.1 | https://sdgs.unep.org/node/345 | Fetched |
| IISD SDG Knowledge Hub | https://sdg.iisd.org/news/one-fifth-of-all-food-wasted-while-783-million-go-hungry-unep-report/ | Secondary |
| UN News | https://news.un.org/en/node/1148036 | Secondary |
| Asharq Al-Awsat (FWI 2021) | https://english.aawsat.com/node/2841041 | Secondary |
| Khaleej Times (UAE 95 kg) | https://www.khaleejtimes.com/uae/uae-1-person-wastes-95kg-food-a-year-on-average | Secondary |
| Gulf News (UAE 197 kg) | https://gulfnews.com/uae/yearly-food-waste-in-uae-pegged-at-197kg-per-person-1.67147552 | Secondary; method unclear |
| edie (USD 1 trn) | https://www.edie.net/food-waste-inflicts-1trn-economic-loss-on-global-scale-un-report-warns/ | Secondary; not checked against primary |
| Trade Magazin (Eurostat 2023) | https://trademagazin.hu/en/eurostat-az-eu-ban-lakosonkent-kozel-130-kilogramm-elelmiszer-veszett-karba-2023-ban | Secondary |
| Eurostat news 27 Sep 2024 | https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20240927-2 | Listed |
| The Grocer (WRAP Courtauld) | https://www.thegrocer.co.uk/food-waste/uk-retail-food-waste-increases-despite-overall-levels-dropping/601388.article | Secondary; old data |
| Grocery Gazette (£316m) | https://www.grocerygazette.co.uk/2026/07/27/uk-supermarkets-throw-away-316m-of-edible-food-each-year/ | title only; not opened |
| ReFED US Food Waste Report 2026 | https://refed.org/food-waste/refed-us-food-waste-report-2026/ | Fetched |
| ReFED retail sector PDF | https://refed.org/uploads/by-sector-retail-1.pdf | Not opened |
| UNEP cold-chain press release | https://www.unep.org/news-and-stories/press-release/amid-food-and-climate-crises-investing-sustainable-food-cold-chains | Fetched |
| FAO Food Price Index (Oct 2026) via bdnews24 | https://bdnews24.com/world/jd567gkbte | Secondary |
| FAO newsroom (older FPI) | https://www.fao.org/newsroom/detail/fao-food-price-index-declines-in-november-for-third-consecutive-month/en | Refers to earlier year |
| FMI OOS study 2002 | https://fmi.org/newsroom/news-archive/view/2002/10/14/new-industry-study-explores-root-causes-of-global-out-of-stock-dilemma | Fetched |

### UAE ecosystem

| Source | URL | Status |
|---|---|---|
| Atlantic Council, UAE food security | https://www.atlanticcouncil.org/blogs/menasource/uae-food-security | Fetched |
| Gulf News, alternative supply sources (25 Oct 2026) | https://gulfnews.com/uae/environment/uae-plans-up-to-five-alternative-food-supply-sources-to-safeguard-against-disruptions-1.500722859 | Fetched; 2040 targets headline only |
| u.ae NFSS 2051 | https://u.ae/en/about-the-uae/strategies-initiatives-and-awards/strategies-plans-and-visions/environment-and-energy/national-food-security-strategy-2051 | Fetched |
| u.ae GFSI | https://u.ae/en/information-and-services/environment-and-energy/food-security/global-food-security-index | Fetched |
| Gulf News GFSI 2022 | https://gulfnews.com/uae/environment/uae-tops-mena-region-in-global-food-security-index-2022-1.91348487 | Secondary |
| AD Media Office, agriculture AED 13.7 bn | https://www.mediaoffice.abudhabi/en/economy/abu-dhabis-agricultural-production-hits-AED13Billion-in-2020/ | title only |
| AD Media Office, ADAFSA data platform | https://www.mediaoffice.abudhabi/en/economy/with-the-guidance-of-mansour-bin-zayed-abu-dhabi-agriculture-and-food-safety-authority-launches-abu-dhabi-agriculture-and-food-security-data-platform/ | title only |
| SCAD Agriculture Statistics 2019 | https://scad.gov.ae/documents/20122/2310653/Agriculture%2520Statistics_2019_Annual_Yearly_en.pdf/404832c3-1ca0-4d8b-04fc-2ede02c549c7 | Not fetched |
| ACCA AB Magazine, Jan 2026 | https://abmagazine.accaglobal.com/global/articles/2026/jan/business/uae-gets-serious-about-food-waste.html | Fetched |
| The National, 7 May 2025 (baseline) | https://www.thenationalnews.com/news/uae/2025/05/07/uae-to-track-household-food-waste-under-nationwide-study | Fetched |
| The National, 5 Mar 2025 (Ramadan) | https://thenationalnews.com/climate/2025/03/05/ramadan-food-waste | Fetched |
| Gulf News Dec 2022 (ADAFSA–ne'ma) | https://gulfnews.com/amp/story/uae%2Fabu-dhabi-to-reduce-food-waste-by-developing-new-baseline-1.92600025 | Fetched |
| WAM, baseline data collection | https://www.wam.ae/en/article/blmzvvg-uae-commences-national-data-collection-phase-for | title only |
| Dubai Law 7/2017 (UAE Food Bank) | https://dlp.dubai.gov.ae/Legislation%20Reference/2017/Law%20No.%20(7)%20of%202017%20Establishing%20the%20UAE%20Food%20Bank%20Foundation.pdf | Listed |
| Zawya, UAE Food Bank board | https://zawya.com/en/economy/gcc/dubai-ruler-issues-decree-to-form-uae-food-banks-new-board-of-trustees-riwbc99x | title only |
| Dubai Media Office, 12 Mar 2024 | https://www.mediaoffice.ae/en/news/2024/march/12-03/mohammed-bin-rashid-issue | title only |
| Zawya, LuLu ITF | https://zawya.com/en/press-release/companies-news/lulu-retail-holdings-plc-announces-its-intention-to-float-on-the-abu-dhabi-securities-exchange-amxfe8cz | Fetched |
| Khaleej Times, LuLu IPO | https://www.khaleejtimes.com/business/markets/uae-retailer-lulu-to-launch-ipo-next-week-sell-25-stake?amp=1 | title only |
| LuLu prospectus | https://ipo.emiratesnbd.com/-/media/ipo/files/lulu/lulu-prospectus-en.pdf | Not fetched |
| RELEX–LuLu | https://www.relexsolutions.com/news/lulu-retail-holdings-to-boost-supply-chain-efficiency-with-relex/ | Fetched |
| Gulf News, HyperMax | https://gulfnews.com/business/retail/carrefour-rebrands-to-hypermax-across-gulf-markets-but-what-about-the-uae-1.500275392 | Fetched |
| The National, MAF no UAE plan | https://www.thenationalnews.com/business/2025/09/18/no-immediate-plans-to-close-uaes-carrefour-stores-operator-says | Fetched |
| Gulf Business, Carrefour Market | https://gulfbusiness.com/en/2026/retail/majid-al-futtaim-launches-premium-carrefour-market-concept-in-uae/ | title only |
| Zawya, Carrefour Market Jumeirah Park | https://www.zawya.com/press-release/companies-news/majid-al-futtaim-unveils-first-premium-carrefour-market-concept-in-the-uae-at-jumeirah-park-centre-d1jfqudr | title only |
| Agthia FY2025 | https://agthia.com/en/media-hub/agthia-delivers-resilient-fy-2025-performance-builds-momentum-stepping-2026 | Fetched |
| Agthia Annual Report 2025 | https://staging2.agthia.com/sites/default/files/2026-04/Annual-Report-2025-English.pdf | Not fetched |
| AD Ports–EFI lease | https://www.adportsgroup.com/en/news-and-media/2025/07/28/ad-ports-group-signs-land-lease-agreement-at-khalifa-port-with-emirates-food-industries-group | Fetched |
| ADQ launches Silal | https://www.adq.ae/newsroom/adq-launches-silal-to-enhance-food-and-agriculture-ecosystem-in-the-uae/ | title only |
| Gulf News, Silal 850 farms (2021) | https://gulfnews.com/business/markets/agri-tech-firm-silal-to-source-30000t-of-fresh-produce-from-850-abu-dhabi-farms-1.1617613965722 | Fetched; may be outdated |
| AD Media Office, Silal KEZAD DC | https://www.mediaoffice.abudhabi/en/environment/silal-inaugurates-one-of-uaes-largest-food-distribution-facilities-at-kezad/ | Fetched |
| AD Media Office, Silal packhouse | https://www.mediaoffice.abudhabi/en/technology/silal-inaugurates-largest-automated-packhouse-in-uae/ | title only |
| Zawya, Silal Fresh | https://www.zawya.com/en/press-release/silal-launches-its-own-fresh-produce-brand-silal-fresh-agibv7ua | title only |
| WAM / Scene Now / Zawya Silal items | https://www.wam.ae/en/article/173yo90-silal-national-agricultural-centre-join-forces ; https://www.scenenow.com/Business/Silal-Expands-to-Ras-Al-Khaimah-Through-National-Agriculture-Partnersh ; https://www.wam.ae/en/article/c2pf8c5-silal-group-expands-blueberry-production-uae ; https://www.wam.ae/en/article/c0sye3a-silal-group-delphy-join-forces-elevate-local ; https://www.zawya.com/en/press-release/companies-news/silal-group-to-showcase-integrated-capabilities-across-the-agriculture-and-food-sector-during-global-food-week-2026-1486870 | title only |
| KEZAD Food Hub page | https://stg.kezadgroup.com/en/sectors-overview/food/abu-dhabi-food-hub | Fetched |
| AD Ports, Axione cold chain (20 May 2026) | https://www.adportsgroup.com/en/news-and-media/2026/05/20/axione-development-to-build-advanced-cold-chain-infrastructure-at-abu-dhabi-food-hub | Fetched |
| Redseer, quick commerce | https://redseer.com/articles/quick-retail-surges-ninja-leads-in-ksa-talabat-and-noon-share-the-lead-in-uae/ | Fetched |
| Zawya, talabat Q-CAAS | https://zawya.com/en/press-release/companies-news/talabat-uae-extends-dark-store-management-solution-to-retail-partners-oqrm7xau | title only |
| AeroFarms AgX | https://thenational-the-national-prod.cdn.arcpublishing.com/business/future/2023/02/15/worlds-biggest-rd-vertical-farm-opens-in-abu-dhabi-to-seed-the-future-of-food ; https://www.wateronline.com/doc/aerofarms-agx-grand-opening-in-abu-dhabi-uae-debut-of-the-world-s-largest-r-d-indoor-vertical-farm-0001 | title only |
| Masdar/Alesca vertical farm | https://www.thenationalnews.com/business/technology/2024/02/12/masdar-city-launches-smart-vertical-farm-with-agritech-firm-in-food-security-push | title only |
| Mina Zayed fish market / redevelopment | https://www.thenationalnews.com/uae/2022/07/25/abu-dhabi-opens-new-fish-market-in-mina-zayed ; https://www.zawya.com/en/press-release/the-department-of-municipalities-and-transport-and-modon-announce-details-of-the-redevelopment-plans-in-mina-gmf63010 | title only |
| Gulf Business, KLP21 | https://gulfbusiness.com/klp21-a-global-benchmark-for-food-and-healthcare-logistics/ | Fetched (2022) |
| Enterprise AM, grain storage | https://enterpriseam.com/logistics/2025/02/05/ad-ports-to-develop-300k-ton-grain-storage-facility-at-khalifa-port/ | title only |
| KEZAD food manufacturing items | https://www.wam.ae/en/article/byx2ymy-kezad-begins-construction-aed150-million-baby-food ; https://www.thenationalnews.com/business/economy/2023/04/28/abu-dhabis-kezad-teams-up-with-al-ghurair-foods-for-food-projects-worth-272m ; https://www.adportsgroup.com/en/news-and-media/2024/05/13/new-golden-spike-production-facility-in-kezad-to-augment-uae-food-security-efforts-for-the-region | title only |
| Slimstock–BinDawood; RELEX–Basamh | https://www.slimstock.com/about-us/news/bindawood-holding-partners-with-slimstock ; https://www.relexsolutions.com/news/basamh-group-selects-relex-to-transform-supply-chain-operations/ | title only |
| Gulf News, Ramadan 33% (2018) | https://gulfnews.com/uae/government/33-per-cent-spike-in-food-waste-daily-in-uae-during-ramadan-1.1854899 | Fetched; weak evidence |
| Khaleej Times, Ramadan restaurants | https://www.khaleejtimes.com/ramadan/ramadan-in-uae-up-to-40-food-untouched-at-restaurants-steps-to-reduce-waste | title only |

### Job market

| Source | URL | Status |
|---|---|---|
| Agthia Supply Planner | https://careers.agthia.com/job/Supply-Planner/1415098633/ | VERIFIED-FULL |
| Talentmate mirror (Agthia) | https://www.talentmate.com/jobs/uae/al-ayn/Supply_Planner/2607-2178-73 ; https://www.talentmate.com/jobs/uae/al-ayn/Supply_Planner/2601-2178-36 | Mirror / SNIPPET-ONLY |
| Foundit (Agthia) | https://www.founditgulf.com/job/supply-planner-agthia-group-pjsc-abu-dhabi-61172096 | SNIPPET-ONLY |
| Etihad Inventory Analyst | https://www.gulftalent.com/uae/jobs/inventory-analyst-650103 | VERIFIED-FULL |
| Unilever NFS Demand Planning | https://careers.unilever.com/en/job/dubai/nutrition-and-food-solutions-demand-planning-assistant-manager/34155/91019135120 | VERIFIED-FULL |
| Associate Demand Planner | https://www.gulftalent.com/mobile/uae/jobs/associate-demand-planner-558559 | VERIFIED-FULL |
| talabat Associate Inventory Controller | https://careers.deliveryhero.com/job/associate-inventory-controller-in-dubai-uae-jid-8393 | VERIFIED-FULL |
| talabat Specialist Demand Planning | https://careers.deliveryhero.com/job/specialist-demand-planning-in-dubai-uae-jid-10197 | VERIFIED-FULL |
| Supply Data Analyst (AW Connect) | https://www.talentmate.com/jobs/uae/dubai/supply-data-analyst/2606-7961-45 | VERIFIED-FULL |
| Ounass UAE National Assistant Planner | https://careers.ounass.com/jobs/7723437-uae-national-assistant-planner | VERIFIED-FULL |
| Al-Futtaim Allocation Analyst | https://www.talentmate.com/jobs/uae/dubai/allocation-analyst-retail-clothing-and-accessories-uae/2604-4881-1070 | VERIFIED-FULL |
| Chalhoub Merchandise Planner | https://careers.chalhoubgroup.com/jobs/8140687-merchandise-planner-fashion | VERIFIED-FULL |
| Al-Futtaim Demand & Supply Planner | https://www.gulftalent.com/uae/jobs/demand-supply-planner-retail-657358 | VERIFIED-FULL |
| Al-Futtaim Head of Planning, Food (M&S) | https://www.talentmate.com/jobs/uae/dubai/head-of-planning-food-retail-mands-uae/2607-1825-1605 ; https://jobxdubai.com/jobs/1413306733-head-of-planning-food-retail-m-s-uae.md | VERIFIED-FULL |
| Wood Graduate Supply Chain (UAE National) | https://gamma.bayt.com/en/uae/jobs/graduate-supply-chain-uae-national-74402991/ | VERIFIED-FULL |
| GMG Replenishment Associate | https://www.talentmate.com/jobs/uae/dubai/replenishment-associate/2608-2000-505 | VERIFIED-FULL |
| EDGE Material Planner | https://careers.edgegroup.ae/job/Abu-Dhabi-Senior-Demand-Planner-Abu/733250122/ | VERIFIED-FULL |
| EDGE Specialist Demand Planning | https://careers.edgegroup.ae/job/Abu-Dhabi-Specialist%2C-Demand-Planning-Abu/733021922 | VERIFIED-PARTIAL |
| NAFFCO Supply Chain Analyst | https://naffco.teamtailor.com/jobs/8234121-supply-chain-analyst | VERIFIED-PARTIAL |
| GMG BI Analyst Everyday Goods | https://careers.gmg.com/jobs/8004966-business-intelligence-analyst-everyday-goods | VERIFIED-PARTIAL |
| GMG Replenishment Associate Geant | https://careers.gmg.com/jobs/3701354-replenishment-associate-geant-dubai | VERIFIED-PARTIAL (2024) |
| MAF Senior Manager Demand Planning | https://www.naukrigulf.com/senior-manager-demand-planning-jobs-in-dubai-uae-in-majid-al-futtaim-10-to-15-years-n-cd-20010198-jid-051225500143 | SNIPPET-ONLY |
| MAF Replenishment Manager | https://www.naukrigulf.com/replenishment-manager-jobs-in-dubai-uae-in-majid-al-futtaim-5-to-7-years-n-cd-20010198-jid-221225500919 | SNIPPET-ONLY |
| MAF Associate Manager Supply Chain | https://www.bayt.com/en/uae/jobs/associate-manager-supply-chain-74754970/ | SNIPPET-ONLY |
| GMG Replenishment Planner | https://www.mncjobsgulf.com/jobs/replenishment-planner-everyday-goods-division-gmg-dubai-uae-dubai-2091960 | SNIPPET-ONLY |
| Spinneys Range Planning Manager | https://www.founditgulf.com/job/range-planning-manager-spinneys-united-arab-emirates-41638619 | SNIPPET-ONLY |
| Grandiose DP&R Manager | https://www.founditgulf.com/job/demand-planning-replenishment-manager-grandiose-supermarket-united-arab-emirates-49975529 | SNIPPET-ONLY |
| MAF Planner | https://www.founditgulf.com/job/planner-majid-al-futtaim-united-arab-emirates-51937872 | SNIPPET-ONLY |
| Bayt Supply Chain Analyst | https://www.bayt.com/en/uae/jobs/supply-chain-analyst-75043690/ | SNIPPET-ONLY |
| GulfTalent Inventory Controller | https://www.gulftalent.com/uae/jobs/inventory-controller-648184 | SNIPPET-ONLY |
| GulfTalent demand planner listing (36 in Abu Dhabi) | https://www.gulftalent.com/uae/jobs/abu-dhabi/title/demand-planner | SNIPPET-ONLY |
| EDGE Senior SC Planning Engineer (Emirati) | https://careers.edgegroup.ae/job/Abu-Dhabi-Senior-Supply-Chain-Planning-Engineer/733085222/ | SNIPPET-ONLY |
| Michael Page salary guide | https://www.michaelpage.ae/salary-guide/uae/procurement-and-supply-chain/supply-chain-demand-supply-inventory-planner | Fetched; unit unclear |
| Michael Page DP manager | https://www.michaelpage.ae/salary-guide/uae/procurement-and-supply-chain/supply-chain-demand-planning-manager | Not fetched |
| jobxdubai salary guide | https://jobxdubai.com/salaries-2026/demand-supply-inventory-planner-procurement-and-supply-chain-supply-chain-salary-abu-dhabi-2026 | Fetched; no method |
| PayScale early-career | https://www.payscale.com/research/AE/Job=Supply_Chain_Planner/Salary/08a42fba/Early-Career-Supply-Chain | Fetched; 7 profiles, 2023 |
| The National / Khaleej Times wage outlook | https://www.thenationalnews.com/business/money/2025/11/25/era-of-aggressive-salary-growth-has-cooled-uae-wages-set-to-increase-by-16-in-2026 ; https://www.khaleejtimes.com/uae-employers-plan-28-pay-rises-in-2027-but-hiring-appetite-cools | Not fetched |
| Unilever UAE early careers | https://careers.unilever.com/en/united-arab-emirates-early-career | Fetched |
| Bright Network UFLP / GulfTalent closed UFLP | https://www.brightnetwork.co.uk/graduate-jobs/unilever/supply-chain-unilever-future-leaders-programme-2027 ; https://www.gulftalent.com/uae/jobs/uflp-graduate-supply-chain-310794 | Fetched / closed |
| MoHRE Emiratisation targets | https://mohre.gov.ae/en/guidance-and-awareness-portal-new/emiratisation-targets | Fetched |
| Gulf Today, Emiratisation H1 2026 | https://www.gulftoday.ae/news/2026/05/07/june-30-is-the-final-deadline-for-private-sector-to-achieve-emiratisation-targets-for-first-half-of-2026 | Fetched |

### Datasets

| Source | URL | Status |
|---|---|---|
| FreshRetailNet-50K dataset card | https://huggingface.co/datasets/Dingdong-Inc/FreshRetailNet-50K | [DOC]; data blocked (403) |
| FreshRetailNet-50K paper (HTML v1 / abs / v2 PDF) | https://arxiv.org/html/2505.16319v1 ; https://arxiv.org/abs/2505.16319 ; https://arxiv.org/pdf/2505.16319v2 | [DOC]/[V] |
| FRN baseline code | https://github.com/Dingdong-Inc/frn-50k-baseline | [CODE] cloned, commit 8af694a |
| Favorita (via paper) | https://ar5iv.arxiv.org/html/2204.07786 | [DOC]; Kaggle page https://www.kaggle.com/competitions/favorita-grocery-sales-forecasting/data blocked |
| M5 (UNIC) | https://www.unic.ac.cy/iff/research/forecasting/m-competitions/m5/ | [DOC] |
| m5-methods repo | https://github.com/umitkaanusta/m5-methods | [DOC] |
| dunnhumby source files | https://www.dunnhumby.com/source-files/ | [DOC] |
| completejourney vignette | https://cran.r-project.org/web/packages/completejourney/vignettes/completejourney.html | [DOC] |
| FAO FLW database | https://www.fao.org/platform-food-loss-waste/flw-data/en/ | [DOC] |
| USDA ERS LAFA | https://www.ers.usda.gov/data-products/food-availability-per-capita-data-system/ | [DOC] |
| UN Comtrade wiki | https://comtradewiki.azurewebsites.net/?p=78 | [DOC] |
| comtradeapicall PyPI | https://pypi.org/project/comtradeapicall/1.2.1/ | [DOC] |
| FCSC staple food imports | https://opendata.fcsc.gov.ae/@federal-customs-authority/staple-food-direct-trade-import | [DOC] |
| FCSC/ADAFSA port shipments 2016 | https://opendata.fcsc.gov.ae/@abu-dhabi-agriculture-and-food-safety-authority/food-shipments-imported-through-abu-dhabi-ports-port-port-type-and-year | [DOC] |
| FCSC crops by emirate | https://opendata.fcsc.gov.ae/@federal-competitiveness-and-statistics-center/crops-data-by-crop-type-and-emirate-in-the-uae | Not opened |
| Bayanat | https://bayanat.ae | Not opened |
| Open-Meteo licence | https://open-meteo.com/en/licence | [DOC] |
| USDA FSIS FoodKeeper | https://catalog.data.gov/dataset/fsis-foodkeeper-data | [DOC] |

### Methods literature

| Source | URL | Status |
|---|---|---|
| Nahmias (1994) NRL 41(6) | https://ideas.repec.org/a/wly/navres/v41y1994i6p739-757.html | [V] |
| Huh et al. (2011) OR 59(4) | https://ideas.repec.org/a/inm/oropre/v59y2011i4p929-941.html | [V-partial] |
| Jain, Rudi & Wang (2015) OR 63(1) | https://ideas.repec.org/a/inm/oropre/v63y2015i1p134-150.html | [V] |
| Cooper et al. (2006) OR 54(5) | https://ideas.repec.org/a/inm/oropre/v54y2006i5p968-987.html | [V] |
| Broekmeulen & van Donselaar (2009) C&OR | https://www.econbiz.de/Record/a-heuristic-to-manage-perishable-inventory-with-batch-ordering-positive-lead-times-and-time-varying-demand-broekmeulen-rob/10003904595 | [V-partial] |
| van Donselaar et al. (2006) IJPE | https://research.tue.nl/en/publications/inventory-control-of-perishables-in-supermarkets/ | [V-partial] |
| Haijema & Minner (2016) IJPE 181 | https://ideas.repec.org/a/eee/proeco/v181y2016ipap215-225.html ; https://research.wur.nl/en/publications/stock-level-dependent-ordering-of-perishables-a-comparison-of-hyb/ | [V] |
| De Moor, Gijsbrechts & Boute (2022) EJOR | https://ideas.repec.org/a/eee/ejores/v301y2022i2p535-545.html | [V] |
| Bakker, Riezebos & Teunter (2012) EJOR | https://ideas.repec.org/a/eee/ejores/v221y2012i2p275-284.html | [V] |
| Karaesmen et al. (2011) chapter | https://ideas.repec.org/h/spr/isochp/978-1-4419-6485-4_15.html | [V-partial] |
| Bijvank & Vis (2011) EJOR | https://ideas.repec.org/a/eee/ejores/v215y2011i1p1-13.html ; https://pure.eur.nl/en/publications/lost-sales-inventory-theory-a-review/ | [V] |
| Makridakis et al. (2022) M5 accuracy, IJF | https://ideas.repec.org/a/eee/intfor/v38y2022i4p1346-1364.html | [V] |
| M5 uncertainty competition | https://pure.unic.ac.cy/en/publications/the-m5-uncertainty-competition-results-findings-and-conclusions/ | [V-partial] |
| PMC M5-related paper | https://pmc.ncbi.nlm.nih.gov/articles/PMC9232271 | Not verified as M5 accuracy paper |
| Kourentzes, Trapero & Barrow (2020) IJPE | https://ideas.repec.org/a/eee/proeco/v225y2020ics0925527319304323.html ; https://eprints.lancs.ac.uk/id/eprint/140119 | [V] |
| Smith & Achabal (1998) MS | https://ideas.repec.org/a/inm/ormnsc/v44y1998i3p285-300.html ; https://www.informs.org/News-Room/INFORMS-Releases/News-Releases/THE-SCIENCE-OF-CLEARANCE-SALES-May-7-1998 | [V] |
| Sanders (UC San Diego Today, 2023) | https://today.ucsd.edu/story/dynamic-pricing-could-cut-greenhouse-gas-emissions-from-landfills-far-more-than-organic-waste-bans | [V-partial]; published citation unverified |
| Marketing Science 43(2) 2024 (dynamic pricing & waste bans) | https://ideas.repec.org/a/inm/ormksc/v43y2024i2p289-316.html | Seen in search, not fetched |
| "Uninformed Choices in Perishables" MS 43(4) | https://econpapers.repec.org/RePEc:inm:ormksc:v:43:y:2024:i:4:p:751-777 | [V-partial] |
| McCombs digital labels | https://news.mccombs.utexas.edu/research/digital-labels-can-help-grocers-waste-less-food/ | Not read |
| Recall-only items [R]: Conrad 1976; Anupindi et al. 1998; Vulcano et al. 2012; Besbes & Muharremoglu 2013; Nahmias 1982; Fries 1975; Chaudhary et al. 2018; van Donselaar et al. 2010; Petropoulos et al. 2022; Croston 1972; Syntetos & Boylan 2005; TSB 2011; Gallego & van Ryzin 1994; Paterson et al. 2011; Labuza 1982 | — (no URL verified) | [R] — DOI check required before citing |

### Competitive landscape

| Source | URL | Status |
|---|---|---|
| RELEX–MAF (2021) | https://www.relexsolutions.com/news/majid-al-futtaim-partners-with-relex-to-tailor-on-shelf-inventory-across-carrefour-stores/ | Fetched |
| Retail Technology Innovation Hub | https://retailtechinnovationhub.com/home/2021/6/18/majid-al-futtaim-selects-relex-tech-for-carrefour-on-shelf-inventory-project | Fetched |
| RELEX Ametller Origen case | https://www.relexsolutions.com/resources/case-ametller-origen-group/ | Fetched |
| RELEX Gartner MQ release | https://markets.financialcontent.com/workboat/article/bizwire-2025-4-16-relex-solutions-named-a-leader-in-the-2025-gartner-magic-quadrant-for-supply-chain-planning | Fetched |
| Gartner MQ abstract | https://www.gartner.com/en/documents/6356179 | Abstract |
| Blue Yonder Supermercados Peruanos | https://blueyonder.com/customers/supermercados-peruanos | Fetched |
| Blue Yonder fresh PDF / grocery page | https://edge.sitecorecloud.io/blueyonderie8e6-corporateefb0-prod6ccb-be06/media/project/blueyonder/corporate/files/resources/transform-fresh-inventory-challenges-into-profit-driving-solutions.pdf ; https://blueyonder.com/industries/grocery-and-convenience | Not read in detail |
| Shelby Report, Afresh $34M | https://theshelbyreport.com/2026/04/21/afresh-raises-34m-to-scale-ai-across-grocery-industry/ | Fetched |
| Afresh announcement | https://afresh.com/resources/afresh-raises-34m | Fetched |
| MMR, Grocery Outlet–Afresh | https://massmarketretailers.com/grocery-outlet-selects-afresh-for-full-store-ordering-including-center-store-and-general-merchandise/ | Fetched |
| Lokad review of Afresh | https://www.lokad.com/review-of-afresh-com/ | Fetched (competitor source) |
| GeekWire, Crisp–Shelf Engine | https://www.geekwire.com/2025/seattle-startup-shelf-engine-acquired-by-retail-data-company-crisp/ | Fetched |
| Food Dive press release | https://www.fooddive.com/press-release/20250325-crisp-acquires-shelf-engine-ai-demand-planning-solution-to-support-optimal-1/ | Fetched |
| GeekWire 2022 layoffs | https://www.geekwire.com/2022/seattle-startup-shelf-engine-lays-off-43-employees-due-to-challenging-economic-conditions/ | Fetched |
| The Grocer, Freshflow | https://www.thegrocer.co.uk/news/ai-startup-wins-10m-to-cut-fresh-food-waste-with-staff-app/719649.article | Fetched; undated |
| FreshPlaza, Freshflow €6.5M | https://www.freshplaza.com/asia/article/9733948/eur6-5m-raised-to-scale-ai-platform-for-grocery-fresh-departments | Fetched |
| Seedtable, Freshflow seed | https://seedtable.com/companies/freshflow/funding-rounds/seed-2025-05 | Fetched |
| Hilton Green Breakfast | https://stories.hilton.com/emea/releases/hilton-green-breakfast-records-62-percent-reduction-in-food-waste-uae ; https://www.hospitalitynet.org/news/4119519/hilton-green-breakfast-records-62-reduction-in-food-waste-across-13-uae-hotels | Fetched |
| Winnow GCC headlines | https://www.hospitalitynet.org/news/4117525.html ; https://mediaoffice.ae/en/news/2020/October/15-10/Emirates-Catering-leverages-Al-technology-to-reduce-Food-waste-by-35-percent ; https://gulfnews.com/uae/food-waste-reduced-by-81-at-this-dubai-hotel-1.64048273 | title only |
| Solar Impulse, IKEA–Winnow | https://solarimpulse.com/solutions-explorer/implementation-stories/winnow-adopted-by-ikea-in-netherlands-to-slash-food-waste-by-54-with-ai-integration | Fetched; host disclaims accuracy |
| FTN News, TGTG Lagardère Abu Dhabi | https://ftnnews.com/?p=59205 | Fetched; undated |
| The National, Peekabox (14 May 2026) | https://www.thenationalnews.com/news/uae/2026/05/14/uae-start-up-sells-surplus-food-at-discount-prices-to-cut-waste-and-ease-cost-of-living/ | Fetched |
| mid-east.info, Carrefour UAE 200 t | https://mid-east.info/carrefour-uae-diverts-over-200-tonnes-of-food-waste-through-flagship-circularity-initiative/ | title only |
| FreshPlaza, AI markdowns | https://www.freshplaza.com/europe/article/9587477/ai-stock-monitoring-might-lead-to-the-decline-of-yellow-sticker-discounts | Fetched |
| Retail Bulletin, Tesco reduced-to-clear | https://theretailbulletin.com/food-and-drink/tesco-move-to-highlight-marked-down-food-bargains-expands-to-300-stores-08-08-2023 | Fetched |
| Wasteless (FAO / EIT Food) | https://agritechobservatory.review.fao.org/en/wasteless ; https://eitfood.eu/startups/startup/wasteless | Fetched; status unconfirmed |
| Gulf Business, talabat grocery | https://gulfbusiness.com/en/2025/retail/talabat-cro-on-the-digital-reinvention-of-grocery/ | Fetched |
| Haijema et al. (2025) IJPE 292 | https://www.sciencedirect.com/science/article/pii/S0925527325003093 | Fetched |
| Bhatia, Gülpınar & Aydın (2026) arXiv | https://arxiv.org/html/2608.23046v1 | Fetched; preprint |
| Phys.org, ESL surge pricing | https://phys.org/news/2025-07-supermarket-surge-pricing-electronic-shelf.html | title only |
| DeHoratius & Raman (2008) MS 54(4) | https://ideas.repec.org/a/inm/ormnsc/v54y2008i4p627-641.html | Fetched |
| Emerald IJPDLM 2022; SDCExec phantom inventory | https://www.emerald.com/ijpdlm/article/52/5-6/414/162042/On-the-causes-of-positive-inventory-discrepancies ; https://www.sdcexec.com/warehousing/retail/news/22877459/retail-insight-phantom-inventory-haunts-retailers-study | Seen, not fetched |

### Food safety and regulation

| Source | URL | Status |
|---|---|---|
| u.ae Federal Law 10/2015 page | https://u.ae/en/information-and-services/health-and-fitness/food-safety-and-health-tips/federal-law-on-food-safety | [LAW] summary |
| FAOLEX/LEAP Federal Law 10/2015 | https://leap.unep.org/en/countries/ae/national-legislation/federal-law-no10-2015-food-safety | [LAW] abstract |
| LEAP Cabinet Resolution 26/2017 | https://leap.unep.org/en/countries/ae/national-legislation/cabinet-resolution-no26-2017-regarding-executive-regulations | title only |
| UAE legislation PDF | https://uaelegislation.gov.ae/en/legislations/1161/download | Not opened |
| LEAP Abu Dhabi Law 2/2008 | https://leap.unep.org/en/countries/ae/national-legislation/law-no-2-2008-food-within-emirate-abu-dhabi | [LAW] entry |
| LEAP Abu Dhabi Reg. 3/2008 | https://leap.unep.org/en/countries/ae/national-legislation/regulation-no3-2008-food-traceability-and-recall | [LAW] abstract |
| Dubai Food Code (English PDF) | https://dmpmedia.dm.gov.ae/uploads/2024/10/Food-Code-2013-English.pdf | [LAW, comparator] fetched |
| Dubai Food Code 2.0 Draft V4 | https://stgportalnew.dm.gov.ae/wp-content/uploads/2020/11/Food-Code-2.0-Draft-Version-4.pdf | Status unverified |
| DM-FSD-GU63 transport guideline | https://www.dm.gov.ae/wp-content/uploads/2024/02/2.-DM-FSD-GU63-Requirements-for-food-transportation-and-delivery-vehicles-guidelines-update.pdf | Search result only |
| Dubai Law 5/2025 Public Health | https://dlp.dubai.gov.ae/Legislation%20Reference/2025/Law%20No.%20(5)%20of%202025%20Concerning%20Public%20Health.html | title only |
| Gulf News, ADAFSA closure | https://gulfnews.com/uae/crime/abu-dhabi-shuts-food-trading-company-for-safety-violations-1.500223622 | [PRACTICE] |
| WTO TBT UAE.S FDS 150-1/2016 | https://members.wto.org/crnattachments/2016/TBT/ARE/16_3066_00_x.pdf | [LAW, draft] fetched |
| GSO 150-1:2013/Amd 2:2022 | https://dgsm.gso.org.sa/store/standards/GSO:811387/?lang=en | Paywalled |
| GSO 150-2:2013 / Cor 1:2014 | https://www.gso.org.sa/store/standards/GSO:611525/?lang=en ; https://gso.org.sa/store/standards/GSO:738325/?lang=en | Paywalled |
| FAOLEX UAE docs (unopened) | https://faolex.fao.org/docs/pdf/uae166087.pdf ; https://faolex.fao.org/docs/pdf/uae175612.pdf | Unverified |
| Codex CXS 1-1985 (rev. 2018) | https://vbs.gov.vu/national-standards/images/catalogue/CXS_001e.pdf | [GUIDANCE] fetched (third-party host) |
| Codex standards list | https://www.fao.org/fao-who-codexalimentarius/codex-texts/list-standards/en/ | [GUIDANCE] |
| USDA AH-66 (2016) | https://ageconsearch.umn.edu/record/348552/files/ah66rev.pdf ; https://ideas.repec.org/p/ags/usdami/348552.html | [GUIDANCE] |
| USDA ARS HB-66 page | https://www.ars.usda.gov/Services/docs.htm?docid=9409 | [GUIDANCE] |
| Federal Law 3/2021 Donations | https://government.ae/-/media/Documents-2024/Federal-Law-No-3-of-2021-regarding-the-Organization-of-Donations.pdf | [LAW] listed; full text not read |
| The National, food handouts law (2022) | https://www.thenationalnews.com/uae/government/2022/01/13/uae-tightens-law-on-charity-and-fundraising-to-include-food-handouts | Secondary |
| UAE Food Bank about | https://www.dm.gov.ae/foodbank/about-food-bank/ | [PRACTICE] |
| The National, event leftovers (28 Nov 2024) | https://thenationalnews.com/news/uae/2024/11/28/uae-to-donate-leftover-food-from-major-events-to-reduce-waste | [PRACTICE] |
| Dubai Media Office, Food Bank–ne'ma | https://mediaoffice.ae/en/news/2025/march/26-03/uae-food-bank-partners-with-the-national-food-loss-and-waste-initiative | [PRACTICE] |
| AD Media Office, ne'ma Ramadan 2026 | https://www.mediaoffice.abudhabi/en/community/national-food-loss-and-waste-initiative-nema-delivers-valuing-our-roots-campaign-during-ramadan-2026/ | [PRACTICE] |
| Zawya, MOCCAE nudges guide | https://www.zawya.com/en/world/middle-east/uae-announces-guide-for-food-waste-reduction-hwfdw8xc | [GUIDANCE] |
| AD Media Office, ADAFSA FLW strategy | https://www.mediaoffice.abudhabi/en/environment/abu-dhabi-agriculture-and-food-safety-authority-launches-food-loss-and-waste-reduction-strategy-and-awareness-campaign/ | [PRACTICE] |
| Singapore Good Samaritan Food Donation Act 2024 | https://sso.agc.gov.sg/Act/GSFDA2024 | Comparator |

### Design and portfolio repositories

| Source | URL | Status |
|---|---|---|
| Project 1 repo / README | https://github.com/akashgajjar07-hue/retail-floor-to-planning-desk ; https://github.com/akashgajjar07-hue/retail-floor-to-planning-desk/blob/main/README.md | Cloned, read |
| Project 1 site | https://akashgajjar07-hue.github.io/retail-floor-to-planning-desk/ | Not opened |
| Project 2 repo / README / LIMITATIONS | https://github.com/akashgajjar07-hue/forecast-vs-instinct ; https://github.com/akashgajjar07-hue/forecast-vs-instinct/blob/main/README.md ; https://github.com/akashgajjar07-hue/forecast-vs-instinct/blob/main/LIMITATIONS.md | Cloned, read |
| Project 2 site | https://akashgajjar07-hue.github.io/forecast-vs-instinct/ | Not opened |
| Project 3 repo / README / METHODOLOGY / DECISIONS / DESIGN_SYSTEM / LIMITATIONS | https://github.com/akashgajjar07-hue/grounded-no-more ; https://github.com/akashgajjar07-hue/grounded-no-more/blob/main/README.md ; https://github.com/akashgajjar07-hue/grounded-no-more/blob/main/METHODOLOGY.md ; https://github.com/akashgajjar07-hue/grounded-no-more/blob/main/docs/DECISIONS.md ; https://github.com/akashgajjar07-hue/grounded-no-more/blob/main/docs/design/DESIGN_SYSTEM.md ; https://github.com/akashgajjar07-hue/grounded-no-more/blob/main/LIMITATIONS.md | Cloned, read |
| Project 3 site | https://akashgajjar07-hue.github.io/grounded-no-more/ | Not opened |
| Datawrapper colour-blindness series | https://www.datawrapper.de/blog/colorblindness-part1 ; https://www.datawrapper.de/blog/colorblindness-part2 ; https://www.datawrapper.de/blog/colorblindness-part3 ; https://www.datawrapper.de/blog/colorblind-check | Fetched |
| Chartability | https://dig.cmu.edu/publications/2022-chartability.html ; https://diglib.eg.org/handle/10.1111/cgf14522 ; https://data.europa.eu/apps/data-visualisation-guide/intro-to-chartability | Fetched |
| Google Fonts specimen; METADATA | https://fonts.google.com/specimen/Bricolage+Grotesque ; https://raw.githubusercontent.com/google/fonts/main/ofl/bricolagegrotesque/METADATA.pb ; https://raw.githubusercontent.com/google/fonts/main/ofl/plusjakartasans/METADATA.pb ; https://github.com/ateliertriay/bricolage ; https://github.com/tokotype/PlusJakartaSans | Fetched; sizes measured locally |
| Wilke, Visualizing uncertainty | https://clauswilke.com/dataviz/visualizing-uncertainty.html | Fetched |
| The Pudding, menus 2026 | https://pudding.cool/2026/06/menu-collection/ | title only |
| OWID food prices | https://ourworldindata.org/food-prices-redesign ; https://ourworldindata.org/volatility-of-food-prices/ | Fetched |
| W3C What's New in WCAG 2.2 | https://www.w3.org/WAI/standards-guidelines/wcag/new-in-22/ | Fetched |
| MDN prefers-reduced-motion | https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion | Fetched |
| BHL public-domain plates | https://hyperallergic.com/541381/over-150000-botanical-illustrations-enter-the-public-domain/ ; https://www.thisiscolossal.com/2020/01/biodiversity-heritage-library-free-download/ ; https://blog.biodiversitylibrary.org/tag/scientific-illustration | Fetched |
| Observable Plot area mark | https://observablehq.github.io/plot/marks/area | Fetched |
| KM tick conventions; KMunicate | https://rdrr.io/github/sachsmc/ggkm/man/geom_kmticks.html ; https://search.r-project.org/CRAN/refmans/ggplot2.utils/html/stat_km_ticks.html ; https://discovery.ucl.ac.uk/id/eprint/10082753/7/Morris_Proposals%20on%20Kaplan%E2%80%93Meier%20plots%20in%20medical%20research%20and%20a%20survey%20of%20stakeholder%20views.%20KMunicate_VoR.pdf | Fetched |
| Inventory ageing reports | https://learn.microsoft.com/en-us/dynamics365/supply-chain/cost-management/inventory-aging-report ; https://www.shipbob.com/blog/inventory-aging-report/ | Fetched |
| GitHub Pages limits | https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits | Fetched |
| DuckDB-Wasm docs / launch / repo | https://duckdb.org/docs/2.0/clients/wasm/overview.html ; https://duckdb.org/2021/10/29/duckdb-wasm.html ; https://github.com/duckdb/duckdb-wasm | Fetched; bundle sizes measured from npm |

---

## Decision register

| Item | Decision |
|---|---|
| **Recommended final project scope** | Use case B: lot-level perishable inventory for a fictional 1-DC, 3-store Abu Dhabi network, 6 SKUs in 3 shelf-life classes. FEFO/FIFO/customer-picking issuing; outdating-aware replenishment; matched-service waste–availability comparison. Complementary: FRN "Stockout Hours" real-data layer and stockout-timing demand adjustment (A as input); bounded last-days markdown under HYPOTHETICAL elasticity (C, cuttable); receipt-side RSL and lead-time stress tests (D as inputs) |
| **Confirmed accessible datasets** | None confirmed by direct inspection this session. Documented and licensed for use: FreshRetailNet-50K (CC BY 4.0; card, paper and code read; **data blocked**); USDA FoodKeeper (CC0); USDA AH-66; UNEP FWI 2024 key messages; FCSC open data (CC BY 4.0; context only) |
| **Rejected datasets** | Favorita (Project 2 rerun risk; unlabelled censoring); M5 and dunnhumby (no stock status or perishables); unverified Kaggle "food waste" sets; UN Comtrade and UAE trade data as modelling inputs (context only) |
| **Proposed core features** | Freshness Clock (signature) with Lot Passport and "Order That Should Not Be Placed" explanation; Waste–Availability Frontier (complement); Stockout Hours real-data panel; Excel workbook; eligibility gates |
| **Deferred features** | Redistribution/transfers; joint ordering–markdown optimisation; temperature-driven dynamic shelf life (Arrhenius); raw meat/fish SKUs; carbon/emissions; DuckDB-WASM sandbox; Power BI if impractical on Mac; RL |
| **Recommended analytical methods** | Lot-level age-structured simulation with conservation and accounting identities; (R,S) lost-sales approximation; EWA-style outdating-aware order-up-to; critical-ratio service targets; newsvendor for single-day items; stockout-time rescaling, censored NB MLE and KM for demand; artificial-censoring evaluation; NB distributional forecast judged by pinball at τ = CR and decision metrics; counterfactual-replay waste attribution; KM lot survival; markdown rule grid under elasticity bands |
| **Fair baseline policies** | B0 competent (R,S) with FEFO, case packs and a blanket 95% target; B1 stockout-adjusted demand; B2 outdating-aware; B3 critical-ratio targets; B4 B2 + markdown; B5 optional hybrid cap; B6 hybrid AI layer. All compared at matched fill and matched waste on common random numbers, frozen before holdout |
| **Assumptions requiring practitioner review** | RSL at receipt by SKU/origin; lead times; case packs/MOQ; review frequency; near-date window; store pull-forward practice; customer picking share; margin and cost bands; disposal cost; inventory record error rates |
| **Unresolved food safety questions** | In-force GSO/UAE.S 150-1 text and maxima (Amd 2:2022); whether the best-before sale prohibition is in force; ADAFSA numeric storage limits; record-retention periods under Reg. 3/2008; donor acceptance criteria and liability; authority-approval route for "other uses" |
| **Unresolved data limitations** | FRN unobserved (dtypes, stockout share, polarity, "stores" meaning, 865 vs 863 SKUs); normalised sales; no inventory, cost, batch or waste data; 90-day window without annual seasonality; no UAE store-level demand; elasticity unidentifiable |
| **Design decisions requiring approval** | Exhibition landing + Studio workspaces + Market-style product chips only; functional ink colours (Lime Ink, Apricot Ink, Spoiled Red, Amber Ink, Fresh Green) added to the palette; status system with icon/pattern/label; single-hue remaining-life ramp; Bricolage display cut (pinned axes) + Plus Jakarta Sans with tabular numerals; no deterioration imagery; quantile dot plots for uncertainty |
| **Minimum conditions before coding begins** | (1) Run `frn_inspect.py` locally, with the three added checks, and record results; (2) obtain and record the in-force UAE/GSO date-marking text, or explicitly design to the stricter draft with a visible caveat; (3) request at least two practitioner conversations (e.g., a grocery replenishment planner and a fresh distributor) and log the outcome honestly, including "no response"; (4) agree the scope split with The Last Dose in writing; (5) commit `HYPOTHESES.md` and the assumptions register; (6) approve the design decisions above; (7) reproduce the Section 18 examples in Excel independently |

## Final recommendation: CONDITIONAL GO

The project should proceed, subject to the seven minimum conditions. Five reasons support going ahead.

First, use case B offers clear, defensible novelty within the portfolio: lot-level state, FEFO and outdating-aware ordering. That novelty maps onto the most frequent planner requirements in the UAE ads (inventory monitoring, safety stock, ageing/expiry/SLOB, service KPIs and Excel).

Second, a credible non-straw-man baseline set exists in the grocery perishables literature, and the matched-service frontier design guards against the weak-baseline problem that Project 3 acknowledged.

Third, FreshRetailNet-50K supplies a real, licensed and differentiated data layer, provided its documented properties survive inspection.

Fourth, the safety boundaries can be designed conservatively now. Gate 0 already applies the stricter draft rule.

Fifth, the stack is proven by Akash's own earlier projects and fits a fanless laptop.

It is **not an unconditional GO** for three reasons. The real-data layer is uninspected. The regulatory caps rest on a 2016 draft. And no practitioner has reviewed a single assumption.

It would become a **NO-GO** in any of three cases. Inspection could show that FRN's hourly flags are unusable (for example, polarity or derivation contradicting the card), in which case the real-data layer collapses into another synthetic exercise. Time pressure from Projects 4 and 5 could force the Excel workbook or the validation phase to be dropped. Or the Last Dose split could leave lot ageing claimed by both projects.

## Conclusion

The most useful outcome of this research is a change of emphasis, not a new algorithm. In fresh food the binding variable is the *age* of stock relative to demand, not its quantity. Planners already know this: it is why "expiry exposure" and "SLOB" recur in UAE ads while "FEFO" never appears by name. A portfolio piece that makes ageing visible, keeps every lot accounted for and compares policies only at equal service will read as operational judgement rather than technique. Equally telling is what the evidence could *not* supply: audited vendor savings, UAE seasonal effects, store-level UAE demand, an in-force date standard and causal markdown elasticities. Those gaps are not embarrassments to hide. They are the substance of the Decision Gap capstone, because they show where intelligent replenishment stalls in practice: on missing lot data, unverified rules and untested assumptions, not on a lack of models.
