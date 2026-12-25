# Which third parties receive data from AI chatbot websites? A small measurement from Moscow

## Question and why it matters

When someone chats with an AI assistant in a browser, the page can also contact other companies, such as analytics and advertising services. This study asks which third parties five chatbot websites contact, how many of them are trackers, and whether they receive the chat title, prompts, chat link, shared link or user e-mail or phone number. Prompts can be about health, so this matters for privacy. The study extends Oliveira et al., "Prompt like a Butterfly, Sting like a Tracker" (PoPETs 2027), which measured nine services from Spain but not Alice or GigaChat.

## Method

I recorded my own browser traffic in Moscow on 24 and 26 December 2026. In each chat I sent the same three prompts by hand (two about liver cancer and a biopsy, one thank-you), created a shared link, and then opened that link without logging in for about 30 seconds. A script, `measure.py`, compared contacted hosts with EasyPrivacy, EasyList, RU AdList and the labels of the 2027 paper, and searched requests for the chat data. It names the type of data found, never the value. I labelled the remaining hosts by hand (`manual_labels.csv`).

- **Accounts:** Alice as a guest; DeepSeek, GigaChat and Perplexity with old free accounts. GigaChat was planned as a guest recording but was made logged in.
- **Browser:** Chrome 159.0.8154.113 with an empty profile. Perplexity's security check did not pass there, so Perplexity was recorded in my own Opera 142 (Chromium 159), with an existing profile and login.
- **Recording:** the Alice chat and both DeepSeek recordings were exported from the browser's developer tools with the VPN off. The others were saved by a small recording tool, which also opened the shared links. The VPN stayed on for other programs, but the recorded browser used a direct connection; its country was checked as RU at the start and end.
- **Mistral: not measured.** Its website did not answer on the direct connection from Russia. A VPN would have changed the location being measured.

## Results

Each cell gives the script's count; the count after manual labelling is in brackets where it differs.

| Recording | Third-party sites | Trackers | Provider's own tracker sites | Data types found in requests to other companies |
|---|---|---|---|---|
| Alice, chat | 1 | 1 | 1 | none found (own tracker: 3 prompts, title, chat link) |
| Alice, shared link | 1 | 1 | 1 | none found (own tracker: shared link) |
| DeepSeek, chat | 7 | 3 (4) | 0 | none found |
| DeepSeek, shared link | 4 | 1 (2) | 0 | none found |
| GigaChat, chat | 10 (8) | 4 (6) | 0 (2) | chat link: Yandex, Mail.ru, Rambler |
| GigaChat, shared link | 3 | 1 | 0 | prompt 1 and shared link: Yandex; shared link: `okr.sbdv.ru` (owner not confirmed, probably Sber) |
| Perplexity, chat | 6 | 4 | 0 | e-mail: Datadog (plain text), Singular (SHA-256 hash) |
| Perplexity, shared link | 6 | 4 | 0 | chat/shared link: Datadog, Singular |
| Mistral | not measured | not measured | not measured | not measured |

Sources: `summary.csv`, `leaks.csv` and `third_parties.csv` in `results.zip`; brackets also use `manual_labels.csv`. For GigaChat, `sbrf.ru` and `stmtag.ru` use Sberbank's name servers, so I count them as the provider's own. `sbdv.ru` is still counted as a third party.

**Contacting a tracker is not the same as sending it chat data.** DeepSeek contacted trackers in both recordings, but no chat data was found in those requests.

## Effect of rejecting cookies

This could not be measured. No service showed a cookie banner, so there was nothing to accept or reject. For Perplexity, an earlier choice may have been stored in the existing browser profile.

## Comparison with the 2027 paper (chat recordings only)

My recordings had no banner, so the script compares them with the paper's "Accept All" condition for free accounts (`compare_with_paper.csv`).

| Service | Seen in both | Only here | Only in the paper |
|---|---|---|---|
| DeepSeek | 4: awswaf.com, cdn-apple.com, cloudflare.com, portal101.cn | 3: hcaptcha.com, volccdn.com, volces.com | 6: cdnhwcqwg14.com, cloudfront.net, google.com, googleadservices.com, googletagmanager.com, gstatic.com |
| Perplexity | 6: datadoghq, cloudflareinsights.com, eppo.cloud, google.com, gstatic.com, singular.net | 0 | 4: cloudflareaccess.com, dubcdn.com, googleadservices.com, googletagmanager.com |
| Mistral | not measured | not measured | not measured |

Google's advertising and tag hosts (`googleadservices.com`, `googletagmanager.com`) are in the paper for both services and were not seen here. The two studies differ in both place and time (Spain, May 2026; Moscow, December 2026), so this study cannot say why.

## New findings for Alice and GigaChat

- **Alice** contacted one outside company, Mail.ru, and no chat data was found in those requests. Yandex's own analytics host, `mc.yandex.ru`, received all three prompts, the title and the chat link. Yandex runs Alice, so this is not third-party sharing, but the prompts do reach its analytics service.
- **GigaChat** sent the chat link to trackers of three outside companies. When the shared link was opened, Yandex also received the text of the first prompt.

## Limits

- "None found" means this method found nothing. It does not prove that nothing is shared. Encrypted or unusual formats, and sharing between servers, are invisible in a browser recording.
- Each service was recorded once, by one user, in one city. Results can change between visits: an earlier, incomplete DeepSeek recording, not in the tables, did show the title and chat link going to `gator.volces.com`.
- Recording methods and browsers were not identical (see Method). Perplexity's existing profile may have affected what was loaded.
- Cookies are removed from the recordings, so identifiers in cookies were not studied.
- For Perplexity, the chat link and the shared link were the same address, so the two cannot be told apart.
- The 2027 paper has no "Reject" browser data for Mistral.
- Some manual labels are inferred from host names or DNS, and four hosts remain `unknown`.
- This is a technical measurement, not a legal judgement.

## Three main findings

1. GigaChat sent the chat link to trackers of 3 outside companies (Yandex, Mail.ru and Rambler), and opening its shared link sent the first prompt to Yandex (`leaks.csv`).
2. Perplexity sent the user's e-mail address to 2 outside companies, in plain text to Datadog and as a SHA-256 hash to Singular (`leaks.csv`).
3. Alice contacted only 1 third-party site, but Yandex's own analytics host received all 3 prompts, the title and the chat link (`summary.csv`, `leaks.csv`).
