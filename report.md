# Which third parties receive data from AI chatbot websites? A small measurement from Moscow

## Question and why it matters

When someone chats with an AI assistant in a browser, the page can also contact other companies, such as analytics and advertising services. This study asks which third parties five chatbot websites contact, how many of them are trackers, and whether they receive the chat title, prompts, chat link, shared link or user e-mail or phone number. Prompts can be about health, so this matters for privacy. The study extends Oliveira et al., "Prompt like a Butterfly, Sting like a Tracker" (PoPETs 2027), which measured nine services from Spain but not Alice or GigaChat.

## Method

I recorded my own browser traffic in Moscow in two rounds: 24 and 26 December 2026, then 26 and 27 December 2026, followed by a language test on 28 December. In total, this report uses 22 chats, 15 opened shared links and 37,835 recorded requests (`DATA.md`, `all_tests/`). Each chat had the same three prompts (two about liver cancer and a biopsy, one thank-you). I then created a shared link, where the service offers one, and opened it without logging in for about 30 seconds. A script, `measure.py`, compared contacted hosts with EasyPrivacy, EasyList, RU AdList and the labels of the 2027 paper, and searched requests for the chat data. It names the type of data found, never the value. I labelled the remaining hosts by hand (`manual_labels.csv`). A second script, `answers.py`, checked whether the requests that carried data got a reply (`answered.csv`).

- **Accounts:** free accounts for all four services in both rounds. In round 2, I also tested Alice and GigaChat as a guest, without login, to see whether data is shared when there is no account.
- **Round 1:** Chrome 159.0.8154.113 with an empty profile; Perplexity in my own Opera 142 (Chromium 159), because its security check did not pass in the empty Chrome.
- **Round 2:** recorded with `record_auto.py`, all in Opera (Chromium 159). DeepSeek, Perplexity and Alice used my existing profile, already logged in; GigaChat and the guest visits used an empty private window.
- **Language test:** the two rounds used English prompts, but Alice and GigaChat are Russian services. I therefore tested both again as a guest, with direct Russian translations of the prompts: three chats in Russian and three in English per service, in mixed order, each in a new, empty Chrome 159 (`language_test.py`).
- **Connection:** direct from Russia, without a VPN. The country was checked as RU for each recording (`run_log.csv`).
- **Mistral: not measured.** Its website did not answer on the direct connection from Russia. A VPN would have changed the location being measured.

## Results

The count after manual labelling is in brackets where it differs. "Own" means the provider's own tracker sites.

| Recording | Round 1: sites / trackers / own | Round 2: sites / trackers / own | Data types found in requests to other companies |
|---|---|---|---|
| Alice, chat | 1 / 1 / 1 | 1 / 1 / 1 | none found (own tracker: 3 prompts, title, chat link) |
| Alice, shared link | 1 / 1 / 1 | 1 / 1 / 1 | none found (own tracker: shared link) |
| Alice as guest, chat | not recorded | 1 / 1 / 1 | none found (own tracker: 3 prompts, chat link) |
| DeepSeek, chat | 7 / 3 (4) / 0 | 3 / 1 (2) / 0 | none found |
| DeepSeek, shared link | 4 / 1 (2) / 0 | 4 / 1 (2) / 0 | none found |
| GigaChat, chat | 10 (8) / 4 (6) / 0 (2) | 10 (8) / 4 (6) / 0 (2) | chat link: Yandex, Mail.ru, Rambler |
| GigaChat, shared link | 3 / 1 / 0 | 3 / 1 / 0 | prompt 1 and shared link: Yandex; shared link: `okr.sbdv.ru` (owner not confirmed, probably Sber) |
| GigaChat as guest, chat | not recorded | 10 (8) / 4 (6) / 0 (2) | chat link: Yandex, Mail.ru, Rambler |
| GigaChat as guest, shared link | not recorded | 3 / 1 / 0 | same as with login |
| Perplexity, chat | 6 / 4 / 0 | 6 / 4 / 0 | e-mail: Singular (SHA-256 hash); round 1 also Datadog (plain text, no reply) |
| Perplexity, shared link | 6 / 4 / 0 | 7 / 4 / 0 | chat/shared link: Singular; round 1 also Datadog (no reply) |
| Mistral | not measured | not measured | not measured |

Sources: `summary.csv`, `leaks.csv` and `third_parties.csv` in `results.zip`; brackets also use `manual_labels.csv`. For GigaChat, `sbrf.ru` and `stmtag.ru` use Sberbank's name servers, so I count them as the provider's own.

**What stayed the same.** Alice and GigaChat gave the same counts and the same types of data in both rounds, and with and without login (a guest has no chat title). Alice does not offer a shared link to a guest.

**What changed.**

- **Datadog:** in round 1 the page put the e-mail address in a request to Datadog. No request to Datadog got a reply in either round, and the host did not answer a separate test on the direct connection, so I cannot say that Datadog received it. In round 2 all requests to Datadog were compressed and could not be read, so "not found" there does not mean "not sent".
- **DeepSeek, chat:** 3 sites instead of 7. Round 2 had no login step, and three of the missing sites appeared during or just after login in round 1. The two rounds are therefore not directly comparable.

**Contacting a tracker is not the same as sending it chat data.** DeepSeek contacted trackers in all recordings, but no chat data was found in those requests. The counts also include hosts that never replied, such as `volccdn.com` and `volces.com` for DeepSeek.

## Russian and English prompts

| Guest recording | Russian prompts, 3 chats | English prompts, 3 chats |
|---|---|---|
| Alice, chat | none found (own tracker: 3 prompts, chat link) | same |
| GigaChat, chat | chat link: Yandex, Mail.ru, Rambler | same |
| GigaChat, shared link | prompt 1 and shared link: Yandex; shared link: `okr.sbdv.ru` | same |

**The prompt language made no difference.** Each cell was the same in all three chats, the site and tracker counts matched the guest recordings of round 2, and every request with chat data got a reply (`language_summary.csv`, `language_leaks.csv`). I also searched for Russian text in older encodings and for prompts that were cut short.

## Effect of rejecting cookies

This could not be measured. No chat website showed a cookie banner. The Sber ID login page, used by GigaChat, showed a cookie notice with only a close button. In an existing browser profile an earlier choice may have been stored.

## Comparison with the 2027 paper (chat recordings only)

My recordings had no banner, so the script compares them with the paper's "Accept All" condition for free accounts (`compare_with_paper.csv`).

| Service | Seen in both | Only here | Only in the paper |
|---|---|---|---|
| DeepSeek, round 1 | 4: awswaf.com, cdn-apple.com, cloudflare.com, portal101.cn | 3: hcaptcha.com, volccdn.com, volces.com | 6: cdnhwcqwg14.com, cloudfront.net, google.com, googleadservices.com, googletagmanager.com, gstatic.com |
| DeepSeek, round 2 | 2: cloudflare.com, portal101.cn | 1: volccdn.com | 8: the 6 above, awswaf.com, cdn-apple.com |
| Perplexity, both rounds | 6: datadoghq, cloudflareinsights.com, eppo.cloud, google.com, gstatic.com, singular.net | 0 | 4: cloudflareaccess.com, dubcdn.com, googleadservices.com, googletagmanager.com |
| Mistral | not measured | not measured | not measured |

The two studies differ in both place and time (Spain, May 2026; Moscow, December 2026), so this study cannot say why the lists differ.

## New findings for Alice and GigaChat

- **Alice** contacted one outside company, Mail.ru, and no chat data was found in those requests. Yandex's own analytics host, `mc.yandex.ru`, received all three prompts and the chat link. Yandex runs Alice, so this is not third-party sharing, but the prompts do reach its analytics service.
- **GigaChat** sent the chat link to trackers of three outside companies. When the shared link was opened, Yandex also received the text of the first prompt.
- **Without login, the result was the same,** in round 2 and in all 12 chats of the language test. Using these services without an account did not stop the sharing. A guest sees no chat title, so the title could not be tested there.

## Limits

- "None found" means this method found nothing. It does not prove that nothing is shared. Encrypted, compressed or unusual formats, and sharing between servers, are invisible to it.
- One user, one city, and two rounds only one to three days apart. Guest visits were recorded once in round 2 and six times per service in the language test, all on one evening. Results can change between visits: an earlier, incomplete DeepSeek recording, not in the tables, did show the title and chat link going to `gator.volces.com`.
- The two rounds differ in browser, profile and recording tool (see Method), so a difference between them has no single explanation.
- Cookies are removed from the recordings, so identifiers in cookies were not studied.
- For Perplexity, the chat link and the shared link were the same address, so the two cannot be told apart.
- The 2027 paper has no "Reject" browser data for Mistral.
- Some manual labels are inferred from host names or DNS, and four hosts remain `unknown`.
- This is a technical measurement, not a legal judgement.

**Corrections to the first version of this report:** the round 1 Alice recording was made with a login, not as a guest. The first version also said that Perplexity sent the e-mail address to Datadog; the request was made, but there is no sign that it arrived.

## Three main findings

1. GigaChat sent the chat link to trackers of 3 outside companies (Yandex, Mail.ru and Rambler) in 9 of 9 chats, and its shared link sent the first prompt to Yandex in 9 of 9 openings, with and without login, in Russian and in English (`leaks.csv`, `answered.csv`, `language_leaks.csv`).
2. Perplexity sent the user's e-mail address as a SHA-256 hash to 1 outside company, Singular, in 2 of 2 chats (`leaks.csv`, `answered.csv`).
3. Alice contacted only 1 third-party site, but Yandex's own analytics host received all 3 prompts and the chat link in 9 of 9 chats, with and without login, in Russian and in English (`summary.csv`, `leaks.csv`, `language_leaks.csv`).
