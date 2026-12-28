# Which third parties receive data from AI chatbot websites?

A small privacy measurement of four chatbot websites, recorded from Moscow in two rounds in December 2026, with an extra language test for the two Russian services. It looks at which outside companies each website contacts, how many of them are trackers, and whether they receive the chat title, prompts, chat link, shared link or user e-mail.

The study extends Oliveira et al., "Prompt like a Butterfly, Sting like a Tracker: A Privacy Analysis of Web and Mobile Conversational AI Agents" (PoPETs 2027), which measured nine services from Spain. Alice and GigaChat were not part of that paper.

**Read the full report: [report.md](report.md)**

## Main findings

1. **GigaChat** sent the chat link to trackers of three outside companies: Yandex, Mail.ru and Rambler. Opening its shared link sent the first prompt to Yandex.
2. **Perplexity** sent the user's e-mail address, as a SHA-256 hash, to one outside company, Singular.
3. **Alice** contacted only one third-party site, but Yandex's own analytics host received all three prompts and the chat link.

All three were the same in both rounds.

**Guest test:** Alice and GigaChat were also tested without login, to see whether data is shared when there is no account. The result was the same: Alice sent the prompts and chat link to Yandex's own analytics host, and GigaChat sent the chat link to the same three outside companies.

**Language test:** the two rounds used English prompts. Alice and GigaChat were therefore tested again as a guest with the same prompts in Russian: three chats in Russian and three in English per service. The prompt language made no difference. All six chats of each service sent the same types of data to the same companies.

## Results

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
| `report.md` | question, method, results, comparison with the paper, limits |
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
| `data/` | tracker lists, public suffix list and the paper's published domain table |

The raw recordings are not published, because they contain private account data. The tables name the type of data found, never its value.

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
