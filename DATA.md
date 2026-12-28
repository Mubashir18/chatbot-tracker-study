# Data from all tests

This file explains every table in this repository. The findings are in [report.md](report.md).

## What was tested

Every chat had the same three test prompts: two about liver cancer and a biopsy, and one thank-you. All recordings were made in Moscow between 24 and 28 December 2026, on a direct connection from Russia.

| Part | Chats | Shared links opened | Requests | What it tests |
|---|---|---|---|---|
| Round 1, 24 and 26 December | 4 | 4 | 9,540 | Alice, DeepSeek, GigaChat and Perplexity with an account |
| Round 2, 26 and 27 December | 6 | 5 | 9,241 | the same four again, plus Alice and GigaChat without login |
| Language test, 28 December | 12 | 6 | 19,054 | Alice and GigaChat without login, three chats in Russian and three in English each |
| **Used in the report** | **22** | **15** | **37,835** | |
| Not used | 7 | 3 | 9,717 | incomplete recordings, a chat with page translation switched on, and trial runs |

## Results by service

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
| `seconds` | time since the first request of the recording |
| `method`, `resource_type` | as reported by the browser |
| `host` | the server that was contacted |
| `kind` | first party, provider's own tracker, tracker, other, or unlabelled, from the lists in `data/` |
| `reply_status` | HTTP status of the reply; 0 means that no reply was recorded |
| `data_found` | types of chat or user data found in the request |

A folder name such as `GIGACHAT-A1-P2-T3-C0-S2-20261228` means: account (A1 guest, A2 free account), prompt language (P1 English, P2 Russian), number of the repeat (T), cookie banner (C0, none shown), and date. Two early recordings, `ALICE-A1-…-20261224-incomplete` and `GIGACHAT-A1-…-20261226-translated`, were named as guest recordings but were made with a login; the `account` column is correct.

## Other tables

| File | Content |
|---|---|
| `results/summary.csv`, `results/third_parties.csv`, `results/leaks.csv` | rounds 1 and 2: counts, contacted hosts, and data types found |
| `results/compare_with_paper.csv` | hosts compared with the PoPETs 2027 paper |
| `language_summary.csv`, `language_leaks.csv` | the same for the language test |
| `answered.csv` | whether requests that carried data got a reply (rounds 1 and 2) |
| `manual_labels.csv` | owner and purpose of hosts that are in no tracker list |
| `run_log.csv` | time, browser and problems of every recording |

## What is left out

The tables contain no links, page paths, cookies, headers, page text, e-mail addresses or phone numbers. The raw browser recordings are not published because they contain private account data.
