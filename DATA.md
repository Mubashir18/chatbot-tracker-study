# Data from all tests

This file explains every table in this repository. The findings of 24 to 28 December are in [report.md](report.md), those of 30 December in [README.md](README.md).

## What was tested

Every chat had the same three test prompts: two about liver cancer and a biopsy, and one thank-you. The recordings in the first table were made in Moscow between 24 and 28 December 2026, on a direct connection from Russia. The second table lists the tests of 30 December.

| Part | Chats | Shared links opened | Requests | What it tests |
|---|---|---|---|---|
| Round 1, 24 and 26 December | 4 | 4 | 9,540 | Alice, DeepSeek, GigaChat and Perplexity with an account |
| Round 2, 26 and 27 December | 6 | 5 | 9,241 | the same four again, plus Alice and GigaChat without login |
| Language test, 28 December | 12 | 6 | 19,054 | Alice and GigaChat without login, three chats in Russian and three in English each |
| **Used in the report** | **22** | **15** | **37,835** | |
| Not used | 7 | 3 | 9,717 | incomplete recordings, a chat with page translation switched on, and trial runs |

| Part, 30 December | Chats | Shared links opened | Requests | What it tests |
|---|---|---|---|---|
| Country test | 47 | 15 | 52,434 | Alice and GigaChat websites without login, from Russia, Sweden, Spain, the US, India and Canada |
| Banner test | none | none | not counted | cookie banner on the start page in 26 countries |
| App test | 19 | none | 11,561 | Alice and GigaChat Android apps without login, from Russia, Sweden and the US |

| Chats in the country test | RU | SE | ES | US | IN | CA |
|---|---|---|---|---|---|---|
| Alice | 3 | 8 | 9 | 6 | 3 | 3 |
| GigaChat | 3 | 2 | 3 | 1 | 3 | 3 |

## Results by service, 24 to 28 December

| Service | What was found | How often |
|---|---|---|
| GigaChat | chat link sent to Yandex, Mail.ru and Rambler | 9 of 9 chats |
| GigaChat | first prompt sent to Yandex when a shared link is opened | 9 of 9 shared links |
| Alice | all three prompts and the chat link sent to Yandex's own analytics host; none found in requests to other companies | 9 of 9 chats |
| Perplexity | e-mail address sent to Singular as a SHA-256 hash | 2 of 2 chats |
| DeepSeek | trackers contacted, but no chat data found in those requests | 2 of 2 chats |

14 of the 22 chats were made without login, all on Alice and GigaChat. Login and prompt language made no difference to who received which type of data.

## `all_tests/`

`recordings.csv` lists every recorded chat and shared link, including those not used in the report. Each row names the file with its requests.

| Column | Meaning |
|---|---|
| `part` | round 1, round 2, language test or not used |
| `service`, `account`, `prompt_language`, `date`, `phase` | what was recorded |
| `note` | number of the repeat, or why the recording is not used |
| `requests`, `hosts` | number of requests and of different hosts |
| `third_party_sites`, `tracker_sites` | the same counts as in the report, before manual labelling |
| `data found outside the service's own hosts` | type of data and the host it was sent to; "(no reply)" means that no such request was answered |
| `file` | table with every request of that recording |

Each request table has these columns:

| Column | Meaning |
|---|---|
| `seconds` | time since the first request of the recording; empty if the recording holds no time for the request |
| `method`, `resource_type` | as reported by the browser |
| `host` | the server that was contacted |
| `kind` | first party, provider's own tracker, tracker, other, or unlabelled, from the lists in `data/` |
| `reply_status` | HTTP status of the reply; 0 means that no reply was recorded |
| `data_found` | types of chat or user data found in the request |

A folder name such as `GIGACHAT-A1-P2-T3-C0-S2-20261228` means: account (A1 guest, A2 free account), prompt language (P1 English, P2 Russian), number of the repeat (T), cookie banner (C0, none shown), and date. Two early recordings, `ALICE-A1-…-20261224-incomplete` and `GIGACHAT-A1-…-20261226-translated`, were named as guest recordings but were made with a login; the `account` column is correct.

## `country_test/`

| File | Content |
|---|---|
| `summary.csv` | one row per chat or shared link: requests, sites, trackers, and data found |
| `leaks.csv` | type of data per country, cookie choice and host; in how many repeats; requests with and without a reply |
| `light_test.csv` | cookie banner and its buttons in 26 countries, or why a country was not measured |
| `source_pages.csv` | icon requests to Yandex for source pages, on GigaChat's website and in its app |
| `recordings.csv` | every recording and the file with its requests |
| `requests/` | every request; same columns as in `all_tests/` |

`cookie_choice` is "no banner", "banner ignored", "only essential" or "all allowed". In a folder name, C0 to C3 mean the same in this order. `requests to trackers after the first page` counts the requests sent after the cookie choice. The country was checked before and after each chat, with a foreign and a Russian site.

## `app_test/`

| File | Content |
|---|---|
| `summary.csv` | one row per chat |
| `leaks.csv` | type of data per country, app and host |
| `hosts.csv` | every host the apps contacted, with its company where known |
| `links.csv` | which data was sent together, when the advertising ID and the first prompt were first sent, and the names of the fields sent to VK |
| `id_reuse.csv` | whether an ID stayed the same between chats; the app's data was deleted before each chat |
| `recordings.csv`, `requests/` | every recording, and every request; `marked_encrypted` means that the request itself says that its content is encrypted |

App versions: Alice 26.38.1, GigaChat 1.44.0.25. "Phone system" marks requests of the phone, not of the app. The first three GigaChat chats of each country were recorded without connections that ignore the phone's proxy setting. A fourth chat from Russia that included them showed no new host.

## `search_check/`

| File | Content |
|---|---|
| `forms.csv` | made-up chat data hidden in 29 forms, and which search found it; the last row is a control with nothing hidden |
| `web.csv`, `app.csv` | what the wider search found in 109 website recordings and 19 app recordings; "found before" says whether the normal search had found it |

The wider search found 27 of 29 forms for a prompt and 26 for a chat number. It misses text cut into single letters and encrypted data. It showed no new company that receives chat data from GigaChat or Alice.

## Words used for the types of data

`prompt1` to `prompt3` are the three test prompts, `conversationurl` is the chat link, `shareurl` the shared link, `title` the chat title and `useremail` the e-mail address.

## Other tables

| File | Content |
|---|---|
| `results/summary.csv`, `results/third_parties.csv`, `results/leaks.csv` | rounds 1 and 2: counts, contacted hosts, and data types found |
| `results/compare_with_paper.csv` | hosts compared with the PoPETs 2027 paper |
| `language_summary.csv`, `language_leaks.csv` | the same for the language test |
| `answered.csv` | whether requests that carried data got a reply (rounds 1 and 2) |
| `manual_labels.csv` | owner and purpose of hosts that are in no tracker list |
| `run_log.csv` | time, browser and problems of every recording, including failed ones. Eight more app chats of 30 December are still being evaluated and are not in this repository |

## What is left out

The tables contain no links, page paths, cookies, headers, page text, e-mail addresses, phone numbers, device IDs or IP addresses. The raw recordings are not published because they contain private account and device data.
