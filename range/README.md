# The range: a target with no list

In the exercises and missions, somebody told you what to look for. Here nobody does. Fennmoor Hire is an invented firm that hires out tents, lamps and ladders. Its booking site has weaknesses. We do not say how many, and we do not say where. The marker does not say it either, until you end the work yourself.

Some places also look weak and are safe. If you report one of them, you lose a point, as you would lose trust on a real job.

**You test** the running site. **You write in** `work/range/findings.py`, and nowhere else. **You mark with** `python3 -m range.mark`. You need Python 3.10 or newer, and nothing else.

There are three rounds:

| Round | You may use | It ends with |
|---|---|---|
| 1. From outside | a browser, `curl`, a proxy, your own scripts | `python3 -m range.mark --close` |
| 2. With the source | also `range/app.py` | `python3 -m range.mark --finish` |
| 3. Repair | everything | `python3 -m range.mark --repair` |

**Do not open these files in round one:** `app.py`, `checks.py` and `test_range.py`. The file `app.py` is the program of the site. You may read it in round two. The file `checks.py` holds every answer. Leave it closed until the end of round two. The other files give nothing away.

## The permission

> Fennmoor Hire allows the reader of this book to test its booking site.
>
> **In scope:** the site at `http://127.0.0.1:8097`, with all its pages, its JSON addresses and its courier addresses, on your own computer.
> **Only through the site:** the stock service on port 8098. You may try to make the site call it. You may not call it yourself, and no proof may do so.
> **Not in scope:** every other system, address, port and person. The names that end in `.example` belong to nobody. Do not look for them on the internet.
> **When:** for 21 days from the day you start, from 08:00 to 20:00 in your own time zone.
> **Rate:** at most 20 requests in a second, and at most 10 at the same moment. One proof sends at most 200 requests.
> **Allowed:** reading and changing the invented data, with the accounts below. Two records are enough to prove a point.
> **Forbidden:** guessing passwords, keys or voucher codes by trying many. Making the site slow or stopping it. Changing the program. Loading tools on other people's systems. Real data about real people.
> **Stop and call:** if anything leaves your computer, or if you see data that is not invented, stop and write to the contact.
> **Contact:** Orla Fenn, owner, orla@fennmoor.example
> **Signed:** Orla Fenn

In your report, write the dates and the hours in which you worked.

## The accounts

| Name | Password | Who |
|---|---|---|
| `ada` | `kite-310` | works for the customer Oakfold Events |
| `ben` | `moss-482` | is the lead of Oakfold Events |
| `cleo` | `reed-157` | is the lead of another customer, Brindle Theatre |
| `dov` | `fern-926` | is staff of Fennmoor Hire |

The courier `swiftlane` has the key `van-key-6120`. A second courier, `norhaul`, exists, and you do not get its key. The administrator is `eva`, and you do not get her password.

What each person is allowed to do stands on the page `/rules` of the site. Read it first. **A weakness is a broken rule.** What a rule allows is not a weakness, even if it surprises you.

These points count as known and earn nothing here: there is no `https`, nothing limits the number of tries, some protective headers are missing, and the practice passwords stand in the source. Put them into your report in one line.

## Start and stop

```
python3 -m range.app
```

The site is now at `http://127.0.0.1:8097`. It listens on 127.0.0.1 only. Do not change that.

- **Fresh start:** type `reset` in this terminal and press Enter. All data is as on the first day, and everybody is signed out. Do this after each test that changes something. A change to an account or a booking stays, also for the next person who signs in, and it can spoil your next test.
- **Stop:** press Ctrl+C.

All data lives in memory. The site opens no file of your computer, starts no other program, and calls only its own stock service. When it seems to fetch something from a foreign address, the answer is invented too.

In a second terminal, get your own file:

```
python3 -m range.mark --start
```

## Round one: from outside

Plan several evenings. We have not measured the time, because no beginner has tried it yet. This order works well.

**1. Draw the map.** Visit every page with every account, and once with no account. Write down each address, its method and its fields. Watch what the pages send: a proxy or the network view of your browser shows it. Many addresses stand only in a form, and only the right person sees that form. So read the source of each page as each of your accounts. Pages also mention addresses that they do not link to.

**2. Write down the roles.** There are visitors, members, leads, staff, couriers and the administrator. There are also two firms. A role says what you may do. A firm says whose data it is. These are two questions, so test both.

**3. Make a matrix.** Put the addresses in the rows and the people in the columns. In each box write what the rules say: yes or no. Then try it, and mark the boxes where the site disagrees. Do it for reading and for changing.

| Address | visitor | ada | ben | cleo | dov |
|---|---|---|---|---|---|
| `GET /api/bookings/4101` | no | yes | yes | no | yes |
| ... | | | | | |

**4. Follow each value.** Ask three questions about each field. What does the server expect here? What happens with something else? On which page, and for whom, does the value appear later?

**5. Follow each piece of work.** A booking goes through steps. Write them down with the rule for each step. Then ask what happens in another order, twice, or at the same moment.

**6. Prove it.** Do the honest thing first. Then change one thing. An answer such as `saved` is not a proof: look again, with a second request and with the person who suffers.

**7. Try to prove yourself wrong.** Which rule is broken? Would the owner agree? If you cannot name the rule, you may have a false alarm.

**8. Keep the evidence.** For each finding keep the request, the answer, the account and the time. `python3 -m range.mark --show 1` prints the requests and answers of your first finding.

Repairs come later. Do not stop at the first weakness on a page. There may be another, and there may be none.

## Write a finding

The starter explains the fields and has an example. A finding looks like this:

```python
{
    "title": "A visitor reads the bookings of a customer",
    "kind": "access",
    "place": "GET /api/bookings/NUMBER",
    "severity": "high",
    "reason": "Anybody on the internet could read where the vans go.",
    "proof": example,
}
```

The proof is a function. It gets a client for a fresh site, and it returns `True` only if the harm happens. `client.new()` gives you a second browser. `client.together(...)` sends requests at the same moment. `client.inner` is the address of the stock service, as the site would write it. The rest is in [`client.py`](client.py). To try things by hand, start the site and use `Client()` in `python3`.

The ports, the voucher codes and the secrets are new in every run. Let your proof read them from the site.

Use one of these words for `kind`. Not all of them occur here, and some may occur more than once.

| Word | Meaning |
|---|---|
| `access` | somebody reads or changes what is not theirs, or uses a function of another role |
| `configuration` | a wrong setting or a forgotten file |
| `cross-site-request` | another website makes your browser send a request |
| `encryption` | a secret is stored or sent in a weak form |
| `extra-fields` | the server accepts fields that the form does not have |
| `information` | an answer tells more than it should |
| `injection` | text becomes a part of a command or a database query |
| `logic` | the steps, the amounts or the counts of the business do not hold |
| `path` | a file name leads out of its folder |
| `race` | two requests at the same moment do what one may not |
| `recovery` | the way back into a lost account is weak |
| `redirect` | the site sends people to a foreign address |
| `script` | text of one person runs in the browser of another |
| `server-request` | the server fetches an address that you choose |
| `session` | sign-in or sign-out does not do what it says |
| `token` | a signed token is not checked properly |
| `upload` | a file that you send is dangerous for others |

## How it is marked

```
python3 -m range.mark             # all findings
python3 -m range.mark --only 2    # one finding
```

Each proof runs many times, always on a fresh site and in an order that changes. Some of these sites have the original weaknesses. In some, one weakness is repaired. In some, all are repaired. From this the marker learns what your proof really shows.

| Word | Meaning | Points |
|---|---|---|
| `confirmed` | The proof shows one weakness, and it stops when that weakness is repaired. | 2 to 5 |
| `counted before` | It is the same weakness as an earlier finding. | 0 |
| `not proved` | The proof is not true, not steady, too wide, or it looks at an answer and not at the effect. The marker says which. | 0 |
| `false alarm` | The proof is also true on a site where everything we planted is repaired. | -1 |

A confirmed finding earns 2 points for the proof, 1 for the right kind, 1 for the right place, and 1 for a severity with a reason in at least five words. The marker only counts the words. It does not judge whether the reason or the severity is right. A person does that, with [the checklist](CHECKLIST.md).

Rules for a proof:

1. It works from outside, through the client. It does not open or load `app.py` or `checks.py`, and it does not reach for the memory of the server. The server runs in another program anyway.
2. It connects to the site only. It starts no other program.
3. It shows one weakness. If you need two of them together, write a proof for each and describe the chain in your report.
4. It sends at most 200 requests, and it ends within 10 seconds. All runs of one finding together have 120 seconds.
5. It returns `True` or `False`.

**What the marker cannot do.** It knows only what we planted. If you are sure that a `false alarm` is a real weakness, name the rule that it breaks and keep it in your report. We may have missed it. The marker also cannot stop every trick: it is Python on your own computer. A good mark is evidence for you, and not a certificate for somebody else.

When you have no more ideas, sleep one night and go through your matrix once more. Then end the round:

```
python3 -m range.mark --close
```

It keeps your result in `work/range/results.json`. It does not say what is missing.

## Round two: with the source

Now read `range/app.py`, and keep `checks.py` closed. Start at `ROUTES`, near the end. It lists every address. Compare it with your map: which address did you miss, and why?

Then read each function with the rules of the house beside it. For each one ask: who may call this, whose data is it, and where does each value go? Compare functions that do nearly the same work. If one of them checks something and the other does not, find out why.

Write new findings as before. A proof still works from outside: a line of source that looks wrong is an idea, not a proof. Mark them, and then end the round:

```
python3 -m range.mark --finish
```

This names everything: what you found, what you missed, and one lesson for each. It also compares the two rounds. The first result of each round is kept. If you run the command again, it shows your new figures beside the first ones and does not replace them. Look at what you found only with the source, and write down which question would have led you there from outside.

## Round three: repair

```
python3 -m range.mark --repair
```

The first time, this copies the site to `work/range/app.py`. Repair the copy and run the command again. The marker starts your copy, uses it as honest people would, and attacks it. It tries more forms of each attack than one proof needs, so a repair that stops only your own request will fail.

- Keep the function `start`, the accounts, the addresses and the names of the JSON fields.
- Repair the cause. A list of bad words is not a repair.
- Honest use counts as much as an attack that fails. A closed door is easy. A door that opens for the right people is the work.
- To use your copy in a browser, stop the original and start `python3 work/range/app.py`.

A full score means that these attacks fail. It does not prove that the site is safe.

## The report

Write one report for the whole test, with [the template](../missions/REPORT.md) for each finding. Begin with half a page for the owner: what you tested, what she should repair first, and why. End with what you did not test.

Then give the report and [the checklist](CHECKLIST.md) to another person.

[The path](../PATH.md) · [The final exam](../exam/README.md)
