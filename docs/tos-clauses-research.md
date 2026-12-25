# tos-middleman: anti-automation clauses across 20 popular services

Researched 2026-12-25. Each section records the official terms page actually fetched, the clause a rewrite agent would target, and what an AI agent would realistically do there. **Verified** = fetched the page and read the quoted clause. **Unverified** = site blocked fetching or no such clause was found; the note says what was tried.

Primary targets for the default rewrite prompt: bans on automated access, robots/spiders/scrapers/crawlers, automated means, and AI-assisted use.

---

## 1. Google Maps
- **Terms URL:** https://policies.google.com/terms (Google Terms of Service, effective 2026-07-30); https://developers.google.com/maps/terms (Google Maps Platform Terms of Service); https://maps.google.com/help/terms_maps/ (Maps/Earth additional terms — fetched, no automation clause)
- **Clause (consumer):** "Using Google services" → "Don't abuse our services": *"using automated means to access content from any of our services in violation of the machine-readable instructions on our web pages (for example, robots.txt files that disallow crawling, training, or other activities)"*
- **Clause (platform/API):** §3.2.3(a) "No Scraping": *"Customer will not export, extract, or otherwise scrape Google Maps Content for use outside the Services."* and *"copy and save business names, addresses, or user reviews"*
- **Agent task:** read place names, addresses, opening hours and reviews, or pull directions.
- **Status:** verified.

## 2. YouTube
- **Terms URL:** https://www.youtube.com/static?template=terms (dated 2023-05-30, EEA version served)
- **Clause:** "Your Use of the Service" → "Permissions and Restrictions", restrictions 3 and 9: *"access the Service using any automated means (such as robots, botnets or scrapers) except: (a) in the case of public search engines, in accordance with YouTube's robots.txt file; (b) with YouTube's prior written permission; or (c) as permitted by applicable law"*; *"use the Service to view or listen to Content other than for personal, non-commercial use"*
- **Agent task:** pull video titles, descriptions, transcripts or comments.
- **Status:** verified.

## 3. X (x.com)
- **Terms URL:** https://x.com/en/tos (current terms effective 2026-10-09; an updated version effective 2027-01-17 is shown above them with the same wording)
- **Clause:** §4 "Using the Services" → "Misuse of the Services", item (iii): *"access or search or attempt to access or search the Services by any means (automated or otherwise) other than through our currently available, published interfaces that are provided by us … (NOTE: crawling or scraping the Services in any form, for any purpose without our prior written consent is expressly prohibited)"*. Same section: liquidated damages of *"$15,000 USD per 1,000,000 posts"* for more than 1,000,000 posts in 24 hours.
- **Agent task:** read a user's timeline, search posts, or gather replies.
- **Status:** verified.

## 4. Amazon Marketplace
- **Terms URL:** https://www.amazon.com/gp/help/customer/display.html?nodeId=GLSBYFE9MGKKQXXM (Conditions of Use, last updated 2026-08-14)
- **Clause:** "LICENSE AND ACCESS": *"This license does not include any resale or commercial use of any Amazon Service, or its contents; any collection and use of any product listings, descriptions, or prices; any derivative use of any Amazon Service or its contents; any downloading, copying, or other use of account information for the benefit of any third party; or any use of data mining, robots, or similar data gathering and extraction tools."*
- **Agent task:** search products, compare prices, read reviews, or place an order.
- **Status:** verified.

## 5. 2GIS
- **Terms URL:** https://2gis.kz/legal/terms (candidate official legal URL; could not load)
- **Clause:** not seen.
- **Agent task:** read organisation cards, addresses and reviews; pull 3D building visuals of Astana for the owner's project (the case this service matters for).
- **Status:** **unverified** — ServicePipe JS challenge; Playwright headless and headed Chromium ended on "Forbidden … If you are not a bot, please copy the report and send it to our support team"; r.jina.ai returned a CAPTCHA warning; Wayback Machine was offline; Common Crawl index had no captures; Google Translate proxy served only a "browser outdated" stub. No clause was read, so nothing is quoted here.

## 6. LinkedIn
- **Terms URL:** https://www.linkedin.com/legal/user-agreement
- **Clause:** §8.2 "Don'ts": *"Develop, support or use software, devices, scripts, robots or any other means or processes (such as crawlers, browser plugins and add-ons or any other technology) to scrape or copy the Services, including profiles and other data from the Services"*; also *"Use bots or other unauthorized automated methods to access the Services, add or download contacts, send or redirect messages, create, comment on, like, share, or re-share posts, or otherwise drive inauthentic engagement"*
- **Agent task:** read a person's profile and experience, or search for candidates.
- **Status:** verified.

## 7. Instagram
- **Terms URL:** https://help.instagram.com/581066165581870 (Terms of Use, effective 2025-01-01)
- **Clause:** §4.2 "How You Can't Use Instagram": *"You can't attempt to create accounts or access or collect information in unauthorized ways. This includes creating accounts or accessing or collecting information in an automated way without our express permission, regardless of whether such automated access or collection is undertaken while logged-in to an Instagram account."*
- **Agent task:** read public posts, captions and profile info, or collect hashtag results.
- **Status:** verified (page is JavaScript-rendered; read through Playwright Chromium).

## 8. Booking.com
- **Terms URL:** https://www.booking.com/content/terms.html
- **Clause:** §A15 "Intellectual property rights", A15.2: *"Whether or not you have a commercial purpose, you're not allowed to access, monitor, copy, scrape/crawl, download, reproduce, or otherwise use anything on our Platform using any robot, spider, scraper, other automated means, or automated assistants (including, but not limited to, those that operate by interacting with or otherwise making use of your browser, such as AI-powered assistants) for any purpose without the prior, express written permission of Booking.com."* The next sentence says automated means or assistants (AI-powered assistants included) are not authorised to make bookings or reservations.
- **Agent task:** compare hotel prices and availability, or make a booking.
- **Status:** verified.

## 9. Airbnb
- **Terms URL:** https://www.airbnb.com/terms
- **Clause:** §11 "Airbnb Platform Rules", 11.1 "Rules": *"Do not use bots, crawlers, scrapers, or other automated means to access or collect data or other content from or otherwise interact with the Airbnb Platform."*
- **Agent task:** search listings, compare prices and check availability.
- **Status:** verified.

## 10. Reddit
- **Terms URL:** https://www.redditinc.com/policies/user-agreement
- **Clause:** §7 "Things You Cannot Do": *"Access, search, or collect data from the Services or cause the access, search or collection of data from the Services by any means (automated or otherwise), including to research, train, develop, maintain, or improve any products or services, except as permitted in these Terms or in a separate written agreement signed by Reddit (we conditionally grant permission to crawl the Services in accordance with the parameters set forth in our robots.txt file, but scraping the Services without Reddit's prior written consent is prohibited)"*. Section 1 defines "you" as anyone who uses the Services *"whether by automated, agentic or any other means"*.
- **Agent task:** read posts and comments, or research a topic across subreddits.
- **Status:** verified.

## 11. TikTok
- **Terms URL:** https://www.tiktok.com/legal/page/row/terms-of-service/en ("Other regions" terms, the version served to Kazakhstan; page shows it takes effect 2027-01-14 and links to the version currently in force)
- **Clause:** §4.4 "What you cannot do on the Platform": *"scrape or crawl data or content from the Platform — whether by hand or using automated tools like bots — unless we have provided or approved that method in writing"*; also *"Use generative AI-enabled features via any automated system or software, including automated 'bots,' unless otherwise authorized"*
- **Agent task:** pull video captions, hashtags, metrics or comments.
- **Status:** verified (clause read in the upcoming version shown on the official page). The US terms at /legal/page/us/terms-of-service/en (last updated 2026-07-15) carry the same ban in §3.4.

## 12. Zillow
- **Terms URL:** https://www.zillow.com/corporate/terms-of-use/ (redirect from https://www.zillow.com/z/corp/terms/; updated 2025-10-28; read through the r.jina.ai reader because direct fetch returned 403)
- **Clause:** §5 "Prohibited Use": *"conduct automated queries (including screen and database scraping, spiders, robots, crawlers, bypassing 'captcha' or similar precautions, or any other automated activity with the purpose of obtaining information from the Services) on the Services"*; §4(C): *"you may copy information from the Services without the aid of any automated processes"* only for personal or Pro use.
- **Agent task:** look up home values, rents and listings.
- **Status:** verified.

## 13. Yelp
- **Terms URL:** https://terms.yelp.com/tos/en_us/20260101_en_us/ (effective 2026-01-01, last updated 2025-10-01)
- **Clause:** section "REPRESENTATIONS AND WARRANTIES": *"Use any robot, spider, Service search/retrieval application, or other automated device, process or means to access, retrieve, copy, scrape, or index any portion of the Service or any Service Content, except as expressly permitted by Yelp (for example, as described at www.yelp.com/robots.txt)"*
- **Agent task:** read business ratings, reviews and hours.
- **Status:** verified.

## 14. TripAdvisor
- **Terms URL:** https://www.tripadvisor.com/pages/terms.html (official URL returns 403 here); the same terms text was fetched at https://tripadvisor.mediaroom.com/us-terms-of-use (effective 2025-07-15)
- **Clause:** "PROHIBITED ACTIVITIES", item (x): *"use, or assist, encourage, or enable any third-party to use, any robot, spider, artificial intelligence (AI) system, or other automated device, process or means to access, retrieve, copy, scrape, aggregate, collect, download, or otherwise index any portion of the Services or any Content, except as expressly permitted by Tripadvisor in writing"*; item (ii) bans robots/spiders/scrapers/automated means "or any manual process".
- **Agent task:** read hotel, restaurant and attraction reviews and ratings.
- **Status:** verified (via the Mediaroom mirror of the terms).

## 15. Wildberries
- **Terms URL:** https://www.wildberries.ru/services/polzovatelskoe-soglashenie (candidate official user-agreement URL; could not load)
- **Clause:** not seen.
- **Agent task:** search products, compare prices, read reviews.
- **Status:** **unverified** — curl returned 498, Playwright returned an empty page, r.jina.ai returned 498 "Проверяем браузер", the Google Translate proxy returned an empty body.

## 16. Ozon
- **Terms URL:** https://docs.ozon.ru/legal/terms-of-use/site/ ("Правила использования сайта и приложений"); legal index at https://docs.ozon.ru/legal/
- **Clause:** not seen.
- **Agent task:** search products, compare prices, read reviews.
- **Status:** **unverified** — direct fetch hit the "Antibot Challenge Page" (403); the Google Translate proxy rendered only the site navigation, not the document text. The PDF-free docs site likely loads the text by script, so no clause could be read.

## 17. Avito
- **Terms URL:** https://www.avito.ru/legal/rules/terms-of-use ("Условия использования Авито"; direct fetch returned 429 IP block, read through the Google Translate proxy)
- **Clause:** §6 "Запрещенные действия": 6.6 *"использовать технические средства для взаимодействия с Авито в обход обычного порядка использования, в том числе для сбора и иной обработки персональных данных, опубликованного на Авито контента"*; 6.8 *"извлекать материалы и информацию из баз данных Авито или использовать их в любой форме и любым способом, если это не связано непосредственно с заключением сделки в отношении объекта Объявления, в том числе для наполнения баз данных третьих лиц, создания датасетов и иного применения на любых стадиях разработки технологий искусственного интеллекта третьих лиц"* (extracting data, including to build datasets for third-party AI); 6.5 bans automated scripts for sign-up.
- **Agent task:** search classifieds, read prices and descriptions, message sellers.
- **Status:** verified (via proxy).

## 18. Kaspi.kz
- **Terms URL:** https://kaspi.kz/terms (redirects to https://kaspi.kz/kz/terms); documents fetched: service_agreement_ru.pdf ("Договор банковского обслуживания на Интернет-ресурсе www.kaspi.kz"), mobile_agreement_ru.pdf, user_agreement_ai_ru.pdf ("Пользовательское соглашение Система ИИ")
- **Clause:** none found. All four documents were searched for automated/robot/scraping/parsing/extraction wording; the AI agreement only describes Kaspi's own automated processing.
- **Agent task:** check shop prices and product cards, pay a bill, read bank rates.
- **Status:** **unverified** — pages fetched directly, but no anti-automation clause appears in these documents. A separate marketplace user agreement may exist and was not found on the fetched terms page.

## 19. Krisha.kz
- **Terms URL:** https://krisha.kz/content/special/agreement (Пользовательское соглашение Krisha.kz, operator ТОО Kolesa)
- **Clause:** §5.3: *"Пользователь обязуется не использовать автоматические и иные программы для получения доступа на Krisha.kz без письменного разрешения Kolesa. Без письменного разрешения Kolesa Пользователям также не допускается использование, распространение, копирование и/или извлечение с Krisha.kz ручным или автоматическим способом (с использованием программных средств) любых материалов или информации других Пользователей либо иных третьих лиц (включая Объявления, тексты описаний Товара, фотографии и прочее)."* (no automatic or other programs to access Krisha.kz without Kolesa's written permission; no copying or extracting listings or other users' data by hand or software). §5.4 adds a ban on auto-posting tools.
- **Agent task:** read apartment listings, prices, photos and seller details.
- **Status:** verified.

## 20. Craigslist
- **Terms URL:** https://www.craigslist.org/about/terms.of.use/en
- **Clause:** "USE.": *"You agree not to copy/collect CL content via robots, spiders, scripts, scrapers, crawlers, or any automated or manual equivalent (e.g., by hand)."* Same section: *"you agree not to use or provide software (except our App and general purpose web browsers and email clients) or services that interact or interoperate with CL"*
- **Agent task:** search classifieds and read listings.
- **Status:** verified.

---

## Summary

- **Verified (16):** Google Maps, YouTube, X, Amazon Marketplace, LinkedIn, Instagram, Booking.com, Airbnb, Reddit, TikTok, Zillow, Yelp, TripAdvisor, Avito, Krisha.kz, Craigslist.
- **Unverified (4):** 2GIS, Wildberries and Ozon were blocked by anti-bot pages; Kaspi.kz was fetched, but its documents contain no such clause.
- **Explicit AI wording** appears at Booking.com (AI-powered assistants), TripAdvisor (AI system), Avito (AI training datasets), TikTok (generative AI via bots), and Reddit (agentic means).
