# Which third parties receive data from AI chatbot websites?

A small privacy measurement of four chatbot websites, recorded from Moscow in December 2026. It looks at which outside companies each website contacts, how many of them are trackers, and whether they receive the chat title, prompts, chat link, shared link or user e-mail.

The study extends Oliveira et al., "Prompt like a Butterfly, Sting like a Tracker: A Privacy Analysis of Web and Mobile Conversational AI Agents" (PoPETs 2027), which measured nine services from Spain. Alice and GigaChat were not part of that paper.

**Read the full report: [report.md](report.md)**

## Main findings

1. **GigaChat** sent the chat link to trackers of three outside companies: Yandex, Mail.ru and Rambler. Opening its shared link sent the first prompt to Yandex.
2. **Perplexity** sent the user's e-mail address to two outside companies: in plain text to Datadog and as a SHA-256 hash to Singular.
3. **Alice** contacted only one third-party site, but Yandex's own analytics host received all three prompts, the title and the chat link.

## Results

The count after manual labelling is in brackets where it differs.

| Recording | Third-party sites | Trackers | Data found in requests to other companies |
|---|---|---|---|
| Alice, chat | 1 | 1 | none found |
| Alice, shared link | 1 | 1 | none found |
| DeepSeek, chat | 7 | 3 (4) | none found |
| DeepSeek, shared link | 4 | 1 (2) | none found |
| GigaChat, chat | 10 (8) | 4 (6) | chat link |
| GigaChat, shared link | 3 | 1 | prompt 1, shared link |
| Perplexity, chat | 6 | 4 | e-mail |
| Perplexity, shared link | 6 | 4 | chat/shared link |
| Mistral | not measured | not measured | not measured |

These results come from one recording per service, by one user, in one city. "None found" does not prove that nothing is shared. Contacting a tracker is not the same as sending it chat data. The report lists all limits. This is a technical measurement, not a legal judgement.

## Files

| File | Content |
|---|---|
| `report.md` | question, method, results, comparison with the paper, limits |
| `results/` | the four result tables, also as `results.zip` |
| `manual_labels.csv` | owner and purpose of hosts that are in no tracker list, with sources |
| `run_log.csv` | every recording, including those not used, and why |
| `check_output.txt` | output of the recording check |
| `measure.py` | creates recording folders, checks recordings, writes the result tables |
| `record.py`, `record_opera.py`, `direct_proxy.py` | record the browser's network traffic while the user chats by hand (Windows) |
| `data/` | tracker lists, public suffix list and the paper's published domain table |

The raw recordings are not published, because they contain private account data. The tables name the type of data found, never its value.

## Run it yourself

`measure.py` needs Python 3.8 or newer and no packages.

```
python measure.py new alice nobanner --account guest
python measure.py check
python measure.py analyse
```

`new` creates a folder for one recording. Save the browser's network export (HAR, sanitized) in `I1`, fill in `info.val`, and record the opened shared link in `I2`. The recording scripts do this step on Windows and also need `pip install websockets`. The country check in them expects `RU`.

Never publish your own `captures` folder.

## Sources of the data files

- `data/spain_may2026.csv`: derived from the paper's repository, [guinucool/pbst2027](https://github.com/guinucool/pbst2027), MIT licence (`data/LICENSE-pbst2027.txt`)
- `data/trackers.txt`: domain rules from EasyList, EasyPrivacy and RU AdList, by the [EasyList authors](https://easylist.to), GPLv3 / CC BY-SA 3.0
- `data/public_suffix_list.dat`: [Public Suffix List](https://publicsuffix.org), MPL 2.0
