# Which third parties receive data from AI chatbot websites?

A small privacy measurement of four chatbot websites and two of their Android apps, recorded between 24 and 30 December 2026: 88 chats, 30 opened shared links and 101,830 recorded requests. It looks at which outside companies each website contacts, how many of them are trackers, and whether they receive the chat title, prompts, chat link, shared link or user e-mail.

The study extends Oliveira et al., "Prompt like a Butterfly, Sting like a Tracker: A Privacy Analysis of Web and Mobile Conversational AI Agents" (PoPETs 2027), which measured nine services from Spain. Alice and GigaChat were not part of that paper.

**Read the report on the tests of 24 to 28 December: [report.md](report.md). The data of every test, including the country and app tests of 30 December, is explained in [DATA.md](DATA.md).**

## Main findings, 24 to 28 December (websites, from Russia)

1. **GigaChat** sent the chat link to trackers of three outside companies, Yandex, Mail.ru and Rambler, in 9 of 9 chats. Opening its shared link sent the first prompt to Yandex, in 9 of 9 cases.
2. **Perplexity** sent the user's e-mail address, as a SHA-256 hash, to one outside company, Singular, in 2 of 2 chats.
3. **Alice** contacted only one third-party site, but Yandex's own analytics host received all three prompts and the chat link, in 9 of 9 chats.

DeepSeek contacted trackers, but no chat data was found in those requests.

**Guest test:** Alice and GigaChat were also tested without login (14 of the 22 chats), to see whether data is shared when there is no account. The result was the same: Alice sent the prompts and chat link to Yandex's own analytics host, and GigaChat sent the chat link to the same three outside companies.

**Language test:** the two rounds used English prompts. Alice and GigaChat were therefore tested again as a guest with the same prompts in Russian: three chats in Russian and three in English per service. The prompt language made no difference. All six chats of each service sent the same types of data to the same companies.

## Country test, 30 December (websites)

Alice and GigaChat without login, 47 chats and 15 opened shared links, from Russia directly and from Sweden, Spain, the United States, India and Canada through a VPN.

| Service | Cookie banner | What was found | How often |
|---|---|---|---|
| Alice | shown, not answered (Sweden, Spain, US) | no prompt sent to Yandex's analytics host; the chat link once | 10 of 10 chats without a prompt |
| Alice | shown, "Allow essential cookies" chosen | **all three prompts** sent to Yandex's analytics host | 10 of 10 chats |
| Alice | shown, "Allow all" chosen (Spain) | all three prompts sent to the same host | 3 of 3 chats |
| Alice | none shown (Russia, India, Canada) | all three prompts sent to the same host | 9 of 9 chats |
| GigaChat | none shown in any country | chat link sent to Yandex and Mail.ru | 15 of 15 chats |
| GigaChat | none shown in any country | first prompt sent to Yandex when a shared link is opened | 14 of 15 shared links |

- The one shared link without a finding (US) loaded only 16 requests, so the page probably did not open fully.
- Rambler answered GigaChat's requests with the chat link from Russia and India. From Spain, the US and Canada no reply was recorded, and from Sweden no such request was seen.
- In 2 of the 15 GigaChat chats (Russia and Canada), one request to Yandex's analytics host held all three prompts. No reply to it was recorded.
- **Cookie banner in 26 countries**, start page only: Alice showed one in 16 of the 22 countries that could be measured, GigaChat in none of 22.

## App test, 30 December (Android)

The Alice and GigaChat apps without login, 19 chats: 7 from Russia, 6 from Sweden and 6 from the United States.

1. **Alice app:** all three prompts went to Yandex Metrica, together with a device ID and the chat number, in 9 of 9 chats. No cookie banner was shown, also not in Sweden and the US, where the website shows one.
2. **Alice app:** device data went to two VK hosts (`e.mail.ru`, `stats.rustore.ru`) in 9 of 9 chats: a device ID, phone model, system version, language, time zone and network operator code. No prompt was found there.
3. **GigaChat app:** no prompt was found in readable requests to other companies, in 10 of 10 chats. The app asked Yandex for the icons of the web pages used as sources and sent the full page addresses, in 10 of 10 chats. In every chat at least two of these addresses name the subject of the question. The website sends only the site name.
4. **Both apps** send Yandex AppMetrica the phone's advertising ID before the first prompt, in 19 of 19 chats. It is the same ID in both apps. Whether Yandex links the two is not known.

Most AppMetrica reports are encrypted, so these tables say nothing about their content.

**Limits of the tests of 30 December:** one day, one user, English prompts, few repeats per country (one complete GigaChat chat from the US, two from Sweden). The computer stood in Moscow; "country" means where the VPN connection came out. The phone was a virtual Android 11 phone. The full method will be described in the final report.

## Results, 24 to 28 December

The count after manual labelling is in brackets where it differs.

| Recording | Third-party sites, round 1 / 2 | Trackers, round 1 / 2 | Data found in requests to other companies |
|---|---|---|---|
| Alice, chat | 1 / 1 | 1 / 1 | none found |
| Alice, shared link | 1 / 1 | 1 / 1 | none found |
| Alice as guest, chat | - / 1 | - / 1 | none found |
| DeepSeek, chat | 7 / 3 | 3 (4) / 1 (2) | none found |
| DeepSeek, shared link | 4 / 4 | 1 (2) / 1 (2) | none found |
| GigaChat, chat | 10 (8) / 10 (8) | 4 (6) / 4 (6) | chat link |
| GigaChat, shared link | 3 / 3 | 1 / 1 | prompt 1, shared link |
| GigaChat as guest, chat | - / 10 (8) | - / 4 (6) | chat link |
| GigaChat as guest, shared link | - / 3 | - / 1 | prompt 1, shared link |
| Perplexity, chat | 6 / 6 | 4 / 4 | e-mail |
| Perplexity, shared link | 6 / 7 | 4 / 4 | chat/shared link |
| Mistral | not measured | not measured | not measured |

The table shows the two rounds; the language test is in `language_summary.csv` and `language_leaks.csv`. The two rounds differ in browser, login and recording tool, so a changed count, such as DeepSeek's, does not show that tracking changed. One user, one city. "None found" does not prove that nothing is shared. Contacting a tracker is not the same as sending it chat data. The report lists all limits and two corrections to its first version. This is a technical measurement, not a legal judgement.

## Files

| File | Content |
|---|---|
| `report.md` | question, method, results, comparison with the paper and limits of the tests of 24 to 28 December |
| `DATA.md` | what each table contains, and all tests at a glance |
| `country_test/` | country test: results, cookie banners in 26 countries, and every request of every recording |
| `app_test/` | app test: results, contacted hosts, reused IDs, and every request of every recording |
| `search_check/` | how well the search finds hidden data, and what it found in all recordings |
| `all_tests/` | every request of every recording of 24 to 28 December, without private content |
| `results/` | the four result tables, also as `results.zip` |
| `manual_labels.csv` | owner and purpose of hosts that are in no tracker list, with sources |
| `answered.csv` | whether the requests that carried data got a reply |
| `language_summary.csv`, `language_leaks.csv` | results of the language test |
| `run_log.csv` | every recording, including those not used, and why |
| `check_output.txt` | output of the recording check |
| `measure.py` | creates recording folders, checks recordings, writes the result tables |
| `answers.py` | writes `answered.csv` |
| `record.py`, `record_opera.py`, `direct_proxy.py` | record the browser's network traffic in round 1 (Windows) |
| `record_auto.py` | recording tool for round 2 (Windows) |
| `language_test.py` | recording tool and analysis for the language test (Windows) |
| `export_tests.py` | writes `all_tests/` (24 to 28 December) |
| `data/` | tracker lists, public suffix list and the paper's published domain table |

The raw recordings are not published, because they contain private account data. `all_tests/`, `country_test/requests/` and `app_test/requests/` hold the same requests without links, cookies, headers or text. The tables name the type of data found, never its value.

## Run it yourself

`measure.py` needs Python 3.8 or newer and no packages.

```
python measure.py new alice nobanner --account guest
python measure.py check
python measure.py analyse
python answers.py
```

`new` creates a folder for one recording. Save the browser's network export (HAR, sanitized) in `I1`, fill in `info.val`, and record the opened shared link in `I2`. The recording scripts do this step on Windows and also need `pip install websockets`. The country check in them expects `RU`.

Never publish your own `captures` or `captures_language` folder.

## Sources of the data files

- `data/spain_may2026.csv`: derived from the paper's repository, [guinucool/pbst2027](https://github.com/guinucool/pbst2027), MIT licence (`data/LICENSE-pbst2027.txt`)
- `data/trackers.txt`: domain rules from EasyList, EasyPrivacy and RU AdList, by the [EasyList authors](https://easylist.to), GPLv3 / CC BY-SA 3.0
- `data/public_suffix_list.dat`: [Public Suffix List](https://publicsuffix.org), MPL 2.0
