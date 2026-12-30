# A proxy between you and the portal

In [PORTAL.md](PORTAL.md) you typed every request with `curl`. That works for ten requests. A real page sends many more, and you do not see them. This lab puts a program in the middle that shows each one, holds it, changes it and sends it again. At the end you write four small tools for its recordings, and a marker checks them.

Everything runs on 127.0.0.1. The portal is vulnerable on purpose. Do not point these commands at a system that you do not own, unless you have written permission.

**No mitmproxy, or an older Python?** Read the steps with our results, then go to [Write your own tools](#write-your-own-tools). That part needs Python 3.10 and nothing else. Our full output is in `results/proxy-run.txt` (there the recordings still lie directly in `work/`), and the screens are in `results/proxy-screen.txt`. We ran it on 28 December 2026 on Linux.

## What stands in the middle

An **intercepting proxy** is a program that receives each request of your browser, and passes it on to the server. The answer comes back the same way. To **intercept** means to stop a message on its way.

```text
browser or curl  ->  proxy, port 8080  ->  portal, port 8088
                 <-                    <-
```

The proxy stands on **your** side. It breaks into nothing. It shows what your own browser sends, and that is the lesson: everything that leaves the browser can be changed by the person who owns the browser. A hidden field, a greyed-out button or a check in JavaScript protects nothing. Only the server can decide.

## Install it and give it limits

We use mitmproxy 12.3.2. It needs Python 3.12 or newer. It gets an environment of its own, beside the main folder:

```text
$ python3 -m venv ../proxy
$ ../proxy/bin/pip install mitmproxy==12.3.2
```

The package has three programs. `mitmproxy` fills the terminal with a screen, `mitmweb` opens a page in the browser, and `mitmdump` only prints. We use `mitmdump` for each step, because you can copy its commands. The keys for `mitmproxy` come later.

Write the limits into a file, so that you cannot forget one:

```text
$ mkdir -p work/proxy-conf work/captures
$ cat > work/proxy-conf/config.yaml <<'END'
listen_host: 127.0.0.1
listen_port: 8080
block_list:
  - '|!~u "^http://127\.0\.0\.1:8088/"|403'
connection_strategy: lazy
upstream_cert: false
onboarding: false
END
```

- `listen_host` is the most important line. Without it, mitmproxy listens on **all** addresses of your computer, and other machines in your network may be able to use it.
- `block_list` answers with 403 for each address that does not start with `http://127.0.0.1:8088/`. In this filter `~u` means "the address matches", and `!` means "not".
- `lazy` and `upstream_cert: false` mean: do not call a server before the request has passed the rule.
- `onboarding: false` switches off a help page that offers the certificate.

Now make a short name for the program. A short name like this lives in one terminal only, so type the line in each new terminal:

```text
$ dump() { ../proxy/bin/mitmdump --set confdir=work/proxy-conf "$@"; }
```

`confdir` is the folder for the settings and the certificate. Without it, mitmproxy uses `.mitmproxy` in your home folder.

## The certificate, and why you do not install it

At its first start, mitmproxy writes some files into `work/proxy-conf`. One of them is `mitmproxy-ca.pem`. It is the certificate of a **certificate authority**, together with its private key.

A browser trusts an HTTPS page if an authority that it knows has signed the certificate of the page. A proxy in the middle cannot have the real certificate of a bank. So it makes a false one for each page, and signs it with its own authority. The browser warns you, unless you tell it to trust this authority. That is what "install the certificate" means.

**This lab does not need it.** The portal speaks plain HTTP, so there is nothing to sign. Do not install the certificate.

**A proxy certificate that stays on a computer is dangerous.** The browser then believes everything that this one key has signed: your bank, your mail, every shop. Whoever copies the key and can stand between you and the network can read and change it all, and you see no warning. This is still true on days when the proxy is not running. If a test with permission needs HTTPS one day:

1. Use a separate browser profile or a test machine.
2. Trust the certificate there and nowhere else.
3. Remove it on the day the test ends, and delete the key.

## Start, and check who listens

You need three terminals, all in the main folder. Start the portal in the first one, with `python3 -m yard.portal`. Start the proxy in the second one, and let it write each flow into a file. A **flow** is one request with its answer:

```text
$ dump -w work/captures/proxy.flow
[10:32:01.129] HTTP(S) proxy listening at 127.0.0.1:8080.
```

The other commands go into the third terminal. First look at the doors. On a Mac, use `lsof -nP -iTCP:8080 -sTCP:LISTEN` (not tested on a Mac):

```text
$ ss -ltn | grep -E ':(8080|8088|8089) '
LISTEN 0      100        127.0.0.1:8080       0.0.0.0:*
LISTEN 0      5          127.0.0.1:8089       0.0.0.0:*
LISTEN 0      5          127.0.0.1:8088       0.0.0.0:*
```

Each line must begin its address with 127.0.0.1. If you see `*:8080` or `0.0.0.0:8080` on the left, stop the proxy and read the settings again.

Now test the limit, before you trust it. The inner service on 8089 is not the portal, so the proxy must refuse:

```text
$ curl -s -x http://127.0.0.1:8080 -o /dev/null -w '%{http_code}\n' \
    http://127.0.0.1:8089/
403
$ curl -s -x http://127.0.0.1:8080 -o /dev/null -w '%{http_code}\n' \
    http://127.0.0.1:8088/orders
401
```

`-x` sends curl through the proxy. The 403 comes from the proxy. The 401 comes from the portal, because we have not signed in.

This rule stops requests that you send by mistake **to the proxy**. It cannot stop the preview page of the portal, which fetches the inner service from the other side.

## Send traffic through it

Sign in as both users, and let each one open their own order. This is the honest use, and we need it for the comparison:

```text
$ curl -s -x http://127.0.0.1:8080 -c work/captures/nils.txt \
    -d 'name=nils&password=anchor-77' http://127.0.0.1:8088/login
... <h1>Welcome</h1><p>Signed in as nils.</p> ...
$ curl -s -x http://127.0.0.1:8080 -c work/captures/mara.txt \
    -d 'name=mara&password=tulip-41' http://127.0.0.1:8088/login
... <h1>Welcome</h1><p>Signed in as mara.</p> ...
$ curl -s -x http://127.0.0.1:8080 -b work/captures/nils.txt \
    http://127.0.0.1:8088/orders
... <a href='/api/orders/1002'>Order 1002</a> ...
$ curl -s -x http://127.0.0.1:8080 -b work/captures/nils.txt \
    http://127.0.0.1:8088/api/orders/1002
{"customer": "nils", "item": "Tea pot", "address": "Mill Lane 9"}
$ curl -s -x http://127.0.0.1:8080 -b work/captures/mara.txt \
    http://127.0.0.1:8088/api/orders/1001
{"customer": "mara", "item": "Blue mug", "address": "Harbour Street 4"}
```

The proxy printed two lines for each, here without the lines about connections:

```text
127.0.0.1:50152: POST http://127.0.0.1:8088/login
              << 200 OK 221b
```

**With a browser.** Never send your daily browser through a proxy: it carries your real sessions, and they would land in the recording. A separate **profile** is an empty browser without your cookies. For Chrome on Linux:

```text
$ google-chrome --user-data-dir="$PWD/work/proxy-profile" \
    --no-first-run --disable-background-networking \
    --proxy-server=http://127.0.0.1:8080 \
    --proxy-bypass-list='<-loopback>' http://127.0.0.1:8088/
```

The strange `<-loopback>` is needed. Chrome does not use a proxy for 127.0.0.1 unless you say so. We tried it without this option: the page opened, and the proxy saw nothing of the portal. Firefox has a similar rule, the setting `network.proxy.allow_hijacking_localhost` in `about:config`. We did not test Firefox.

We tested Chrome without a window. Even this empty profile tried to call home, and the limit held:

```text
127.0.0.1:38494: GET http://clients2.google.com/time/1/current?cup2key=ML-DS…
              << 403 Forbidden 0b
```

You will also see "The client does not trust the proxy's certificate". That is correct, because you did not install it.

Close this browser before you continue. Then stop the proxy with Ctrl+C. The recording is in `work/captures/proxy.flow`.

## Read a sign-in, and find the session

`-n` starts no proxy, and `-r` reads a recording. The last word is a filter: `~m` is the method, and `~b` is a text in a body. More `flow_detail` prints more:

```text
$ dump -nr work/captures/proxy.flow --set flow_detail=3 '~m POST & ~b nils'
127.0.0.1:50152: POST http://127.0.0.1:8088/login
    Host: 127.0.0.1:8088
    User-Agent: curl/8.18.0
    Accept: */*
    Proxy-Connection: Keep-Alive
    Content-Length: 28
    Content-Type: application/x-www-form-urlencoded

    name: nils
    password: anchor-77

 << 200 OK 221b
    Server: LarkspurPortal/1.4
    Date: Mon, 28 Dec 2026 09:32:03 GMT
    Content-Type: text/html; charset=utf-8
    Content-Length: 221
    Set-Cookie: sid=5fd6936f5268fc4ab124154be3f42f28; Path=/
    ...
```

Read three things in it:

1. The password is there in plain text. A recording is as secret as the passwords in it.
2. `Set-Cookie` gives the browser the name `sid` and a random value. Look at the other requests with `dump -nr work/captures/proxy.flow --set flow_detail=2 '~u /orders'`. The first one is our test from before the sign-in. It has no cookie, and the answer is 401. Each request after the sign-in carries `Cookie: sid=...`. The password never comes again. So `sid` **is** the session: whoever sends this value is Nils.
3. After `Path=/` there is no `HttpOnly`. That is flaw 3 of the portal.

How do you know which cookie is the session, if a page sets five? Leave out one at a time and send the request again. When the portal no longer knows you, you have found it.

## The two-user test

The question is: can Nils read what belongs to Mara? Take **her** request, change **only** the session, and send it again. If you change two things, you do not know which one made the difference.

Cut her request out of the recording. Then take the session of Nils from his cookie file, where the name stands in column 6 and the value in column 7:

```text
$ dump -nr work/captures/proxy.flow -w work/captures/order.flow '~u /api/orders/1001'
$ NILS=$(awk '$6=="sid" {print $7}' work/captures/nils.txt)
```

`-C` sends the requests of a file again. This is called a **replay**. `--modify-headers` has three parts: a filter (`~q` is a request), the name of the header, and its new value:

```text
$ dump -n -C work/captures/order.flow --modify-headers "/~q/Cookie/sid=$NILS" \
    -w work/captures/replay.flow --set flow_detail=3
[replay]: GET http://127.0.0.1:8088/api/orders/1001
    Host: 127.0.0.1:8088
    User-Agent: curl/8.18.0
    Accept: */*
    Proxy-Connection: Keep-Alive
    Cookie: sid=5fd6936f5268fc4ab124154be3f42f28

 << 200 OK 71b
    ...
    {
        "customer": "mara",
        "item": "Blue mug",
        "address": "Harbour Street 4"
    }
```

This option replaces the whole `Cookie` header. The portal has one cookie, so that is fine here. If a page has more, write them all.

Compare the two answers:

| Request for order 1001 | Session | Status | Address of Mara in it |
|---|---|---|---|
| first, honest | Mara | 200 | yes, and it is hers |
| replay | Nils | 200 | **yes, and it is not his** |

Do not decide by the status. A page can say 403 and still contain the data, and it can say 200 with the words "not allowed". Look for something that only the owner should see. Here it is "Harbour Street 4".

This one record is enough. Stop here, and do not collect the others.

## Replay with small changes

Now make sure that you understand the result. Change one thing at a time, and guess the answer before you look. An empty value removes the header, so this is a visitor without a session:

```text
$ dump -n -C work/captures/order.flow --modify-headers '/~q/Cookie/' \
    -w +work/captures/replay.flow --set flow_detail=3
 << 401 Unauthorized 20b
        "error": "sign in"
```

The next one keeps the session of Mara and asks for an order that does not exist. The two parts of `--map-remote` are the old text and the new text of the address:

```text
$ dump -n -C work/captures/order.flow \
    --map-remote '|/api/orders/1001|/api/orders/9999' \
    -w +work/captures/replay.flow --set flow_detail=3
 << 404 Not Found 21b
        "error": "no order"
```

So the portal asks "is somebody signed in?" and "does the order exist?". It does not ask "is it yours?". That is the cause, and it belongs in your report.

The `+` before the file name adds to the file. Without it, the old replay would be gone.

## Change a request in flight

A replay happens later. You can also change a request while it is on its way. Start the proxy again in the second terminal, with a rule:

```text
$ dump --map-remote '|/api/orders/1002|/api/orders/1001'
```

Nils now asks for his **own** order:

```text
$ curl -s -x http://127.0.0.1:8080 -b work/captures/nils.txt \
    http://127.0.0.1:8088/api/orders/1002
{"customer": "mara", "item": "Blue mug", "address": "Harbour Street 4"}
```

He asked for 1002, and the portal received 1001. The sender saw no sign of it. In a browser, the address line would still show 1002. Stop the proxy with Ctrl+C.

## The same with the keys of mitmproxy

This is the screen that most people mean by "a proxy":

```text
$ ../proxy/bin/mitmproxy --set confdir=work/proxy-conf
```

```text
Flows
>>10:28:37 HTTP  GET        127.0.0.1 /api/orders/1001           200 …plication/json   71b   3ms
  10:28:38 HTTP  GET        127.0.0.1 /api/orders/1002           200 …plication/json   65b   2ms
```

Send a request with curl or the browser, and it appears as a line. `>>` marks the line that your keys work on.

| You want to | Keys | The same with mitmdump |
|---|---|---|
| move, open, go back | arrows, Enter, `q` | `dump -nr FILE --set flow_detail=3` |
| see request, answer, details | Tab, inside a flow | the same |
| show only some flows | `f`, a filter such as `~u orders`, Enter | the filter as the last word |
| do the two-user test | `D` copies the flow, then `e` and `1` for the cookies. Tab goes to the value, Enter opens it. Delete it, type the other session, Esc, `q`. Then `r` sends it | `-C` with `--modify-headers` |
| hold requests | `i`, then `~q & ~u orders`, Enter | none, because nobody is there to answer |
| change a held request | `e` and `4` for the path. Go down to the number, Enter, type the new one, Esc, `q` | `--map-remote` |
| let it go | `a` | none |
| save what you see | `w`, then a name such as `work/captures/screen.flow`, Enter | `-w` |
| leave | `Q` | Ctrl+C |

While a request is held, curl or the browser waits. If a page seems to hang, look at the proxy first. `r` writes the new answer over the old one, so press `D` before `r` if you need both. `?` shows all keys.

## Keep the proof, and clean it before you share it

Put both recordings together, and write down the checksum. It shows later that nobody has changed the file. Yours will be different:

```text
$ cat work/captures/proxy.flow work/captures/replay.flow > work/captures/all.flow
$ sha256sum work/captures/all.flow
a9a33826d1e25205e6574cd25393b2d38402b3124ab0809813f5ac6cb8f6fc8e  work/captures/all.flow
```

On a Mac, `shasum -a 256` does the work of `sha256sum`. We did not test the Mac commands in this guide.

For the report you need a copy without secrets. A flow file is hard to edit, so change it into JSON first. mitmproxy can run your own Python code: this is called an **addon**. It is a class, and mitmproxy calls its functions by name: `load` at the start, `response` for each answer, and `done` at the end:

```text
$ cat > work/export_flows.py <<'END'
"""Write the flows that mitmdump reads into one JSON file."""
import json
import pathlib

from mitmproxy import ctx


class FlowsToJson:
    def load(self, loader):
        loader.add_option("json_file", str, "work/captures/flows.json", "where to write")
        self.flows = []

    def response(self, flow):
        ask, answer = flow.request, flow.response
        self.flows.append({
            "id": len(self.flows) + 1,
            "method": ask.method,
            "url": ask.url,
            "request_headers": list(ask.headers.items(multi=True)),
            "request_body": ask.get_text(strict=False),
            "status": answer.status_code,
            "response_headers": list(answer.headers.items(multi=True)),
            "response_body": answer.get_text(strict=False)})

    def done(self):
        text = json.dumps(self.flows, indent=1, ensure_ascii=False)
        pathlib.Path(ctx.options.json_file).write_text(text + "\n", "utf-8")
        print(f"{len(self.flows)} flows in {ctx.options.json_file}")


addons = [FlowsToJson()]
END
$ dump -q -nr work/captures/all.flow -s work/export_flows.py \
    --set readfile_filter='~u ^http://127\.0\.0\.1:8088/'
9 flows in work/captures/flows.json
$ chmod 600 work/captures/*.flow work/captures/flows.json work/captures/nils.txt work/captures/mara.txt
```

`readfile_filter` leaves out all that is not the portal. Our recording had ten flows, and one was our test with port 8089. **We used only curl for it.** If you also opened the portal with the browser, you have more flows, and their numbers are different.

The last command allows only you to read these files. The recordings hold two passwords and two sessions, and each cookie file holds a session. None of them leaves your computer.

Before you give away any recording, look for these things:

- cookies in `Cookie` **and** in `Set-Cookie`
- passwords in forms, and keys in the header `Authorization`
- tokens in addresses. They also travel in `Referer` and `Location`
- the same values once more in the text of a page
- people. The address of Mara is the proof here. In a real report, show as little of it as you can
- your own computer: `User-Agent` names your browser and often your system

Do not simply delete the lines. If both sessions are gone, nobody can see that a **different** person got the data. Give each secret a label. `sid=REMOVED-2` and `sid=REMOVED-4` hide the values and still show two sessions. This is your task now.

## Write your own tools

You need only the standard library and Python 3.10 or newer. The real recording from above is in `results/proxy-flows.txt`, so you can start here without mitmproxy. Its sessions ended when we stopped our portal.

```text
$ mkdir -p work
$ cp yard/proxy_lab.py work/proxy_lab.py
$ python3 -m yard.test_proxy
```

Write the four functions in `work/proxy_lab.py`. The top of the file shows what a flow looks like. The marker says `Rules kept: 0 of 49.` at first, and names each rule that is still open. **There is no answer file for this lab in the repository.**

For all four: the input stays as it was. If you want to change a flow, change a copy.

### 1. `with_session(flows, name)`

Which requests were sent by somebody who is signed in? Return the list of their ids.

- The ids are in the order of the recording. Take the `id` from the flow and do not count yourself. No flows give an empty list.
- The name of the header counts in any letters: `Cookie`, `cookie`, `COOKIE`. The name of the cookie counts exactly: `SID` is not `sid`.
- The whole name of the cookie counts. `mysid`, `sid2` and `last=sid=a1` are not `sid`. The space after `;` can be missing.
- There can be two `Cookie` headers in one request, and the session can be in either. Each id comes once.
- A cookie without a value is no session. The value begins after the first `=` and can contain more of them.
- Only the `Cookie` header of the request counts, not `Set-Cookie`, the address or a body. The answer can be missing.

### 2. `swap_session(flow, name, value)`

Build the request for the two-user test. Return a new flow. You do not send it.

- The cookie `name` has the new value. The rules for names are the same as above.
- Nothing else changes: other cookies, other headers, their order, id, method, address and body. This is also true if the old value stands there too.
- If the cookie is there several times, each one changes.
- `status`, `response_headers` and `response_body` are `None`. The old answer does not belong to the new request.
- `ValueError` if the request has no session. You would test a visitor and not a second user.
- `ValueError` if the new value is the old one. You would compare a person with themselves.
- `ValueError` if the new value is empty, or has a space, a tab, a `;` or a line break in it. These could add a second cookie or a second header.

### 3. `crossed(own, other, name, marks)`

`own` is the request of the owner, and `other` is the same request from another person. `marks` is a list of texts that only the owner should see. Return `True` if data crossed to the other person, and `False` if not.

- It is right for the recording: Nils gets order 1001, and the visitor does not.
- The status does not decide.
- One mark in the answer to `other` is enough.
- A mark counts in the body and in the value of a header of the answer. This is true for both people. The name of a header does not count.
- JSON can write `ë` as `\u00eb` or as `\u00EB`. Find the mark anyway, also if no header says that the body is JSON.
- HTML can write `&` as `&amp;` and `'` as `&#x27;` or `&#39;`. Find the mark anyway. `html.unescape` knows all these signs.
- `other` can be a visitor without a session.

The other rules are about broken tests. A broken test that says `False` is worse than no test, because somebody believes it. So raise `ValueError`:

- if one of the marks is missing in the answer to the owner
- if both requests carry the same session, or the owner has none. `name` is the cookie with the session, and it is not always `sid`. All other cookies may be the same
- if method, address or body of the two requests are different
- if there are no marks, if a mark is empty, or if a mark stands in the address or in the body of the request. The server may only repeat what you sent. A mark also stands there if it is written in the way of addresses and forms: `Mill%20Lane` and `Mill+Lane` are both the mark `Mill Lane`. `urllib.parse.unquote_plus` reads them
- if the status or the body of one answer is `None`. One of the two is enough

Outside this lab, and not marked: a request with two different cookies of the name `name`, and marks with a quotation mark or a `\` in them.

### 4. `clean(flows, names)`

Return a copy of the recording without its secrets. `names` is a set such as `{"sid", "password"}`. A value is secret if it belongs to one of these names. Here the names count in any letters, on both sides: `{"SID"}` finds `sid`, and `{"sid"}` finds `SID`.

- **The recording.** No session and no password is left, and all the rest is as before. That includes the number of flows, their ids, and `Content-Length`, which still tells the length of the original.
- **Cookies.** Look in `Cookie` and in `Set-Cookie`. Each of them can come twice in one flow. The name of the cookie and words such as `Path=/` and `HttpOnly` stay, because they are proof.
- **Headers.** If the name of a header is in `names`, its value is secret, in requests and in answers. For `Authorization`, the secret is the part after the first space. The word before it, such as `Bearer`, may stay or go. Without a space, the whole value is the secret.
- **Forms and addresses.** Look at the fields of a form in the body of a request, if its `Content-Type` is `application/x-www-form-urlencoded`. Look also at the fields after the `?` in the address. One name can come several times, and each value is secret. Other fields stay, also the empty ones. The part after a `#` stays too.
- **JSON.** Look in the bodies of requests and answers with the `Content-Type` `application/json`, at each depth. In this lab the secret values are texts. If such a body is not correct JSON, go on without an error.
- **Content-Type.** Its name and its value count in any letters, and something like `; charset=utf-8` can follow. A body of another type, or with no type, is not searched for new secrets: `password=` in a help text is only a word.
- **Everywhere.** When you know a secret, remove it from all addresses, header values and bodies, also in the middle of a text and in flows that came **earlier**.
- **Percent signs.** Remove also the forms that `urllib.parse.quote(value, safe="")` and `quote_plus(value)` write. Not every program writes the same form. So if a field of a form or an address had the secret as `sun%7E1`, remove this exact form everywhere, and also `sun~1`.
- **JSON signs.** JSON writes `"` as `\"`, and can write `ë` as `\u00eb`. Remove also the two forms `json.dumps(value)[1:-1]` and `json.dumps(value, ensure_ascii=False)[1:-1]`.
- **Longest first.** If one secret is the start of another, no tail of the longer one stays.
- **Labels.** The new text is `REMOVED-` and a number. One secret has the same label everywhere. Two secrets have two labels. You choose the numbers. A secret can be as short as `1`. It must not damage a label that you have just written, so `REMOVED-1` stays whole. If you replace one secret after the other, this goes wrong.
- **Empty.** An empty value is no secret, and `None` stays `None`, also if the headers say that the body is JSON or a form.

The result must fit into a JSON file.

Outside this lab, and not marked: a token that stands **only** in `Location`, in `Referer` or after a `#`. Your tool removes a secret there if it knows it from another place, but it does not have to search there for new ones. The same is true for forms in answers, and for other spellings than the ones above. In real work, look for them with your own eyes.

<details><summary>Hint for 1 and 2</summary>

Write one small function that returns all cookies of a request as pairs. `part.partition("=")` splits at the first `=` only. Three of the four functions can use it. `copy.deepcopy` copies the lists inside a flow, and `dict(flow)` does not.

</details>

<details><summary>Hint for 3</summary>

First write a function "is this mark in this answer?" that looks in several texts: the body, `html.unescape(body)`, the header values, and each text inside `json.loads(body)`. Then use it twice, for the owner and for the other person. Check all broken tests before you compare.

</details>

<details><summary>Hint for 4</summary>

Go through the recording twice. In the first round, only collect the secrets and give each one its label. In the second round, replace. `str.replace("", "x")` puts an x between all letters, so leave out empty values. For the second round, `re.sub` with all secrets in one pattern, the longest first, goes through a text once and never touches a new label. `re.escape` makes a secret safe for a pattern.

</details>

### Mark it, then use it

```text
$ python3 -m yard.test_proxy
...
Rules kept: 49 of 49.
```

If you made a recording of your own, clean it. Then do not trust your tool: search for the values that you know. The first file has them, and the second must have none:

```text
$ python3 work/proxy_lab.py work/captures/flows.json work/captures/flows-clean.json
with a session: [4, 5, 6, 7, 9]
9 flows in work/captures/flows-clean.json
$ SIDS=$(awk '$6=="sid" {print $7}' work/captures/nils.txt work/captures/mara.txt)
$ grep -c -e "$SIDS" -e tulip-41 -e anchor-77 \
    work/captures/flows.json work/captures/flows-clean.json
work/captures/flows.json:9
work/captures/flows-clean.json:0
```

The program writes a new file and never over an old one. If you run it again, choose a new name for the clean copy.

The numbers in this result are from our recording without the browser. If you used the browser, yours are different, but the last one must still be 0. `grep -c` counts lines. Now read the clean file once with your own eyes, before you send it.

A full score means that these 49 rules hold. It does not mean that your tool finds every secret. It knows only the names that you give it. It does not look for new secrets in HTML, in `Location` and `Referer`, in compressed or coded text such as Base64, or in JSON values that are numbers. The person who sends the file is responsible, not the tool.

## Stop, and check that nothing listens

Stop the proxy and the portal with Ctrl+C, and close the browser with the separate profile. Then ask again who listens:

```text
$ ss -ltn | grep -E ':(8080|8088|8089) '
$
```

No line means that all three doors are closed. If there is a line, a program is still running in some terminal.

At the end, delete what you no longer need: the browser profile, the folder `work/proxy-conf` with the key of the authority, and the cookie files. If you ever changed the proxy setting of a browser by hand, change it back. Otherwise it finds no page any more.

## Burp Suite and ZAP

Both are intercepting proxies too. They listen on 127.0.0.1, port 8080, or a port you choose, and the two-user test works in the same way. **Burp Suite** has windows in place of keys. Its Repeater is the replay of this lab, and it comes with a browser that is ready to use. The Community Edition is free, but it cannot save a project, and it has no scanner. The paid Professional edition has both. **ZAP** is free and open source. It can do the same by hand, and it also has a scanner: Chapter 23 used that part. mitmproxy has no scanner, but it is easy to control from a script, so we chose it here. Learn one of them well. None of them knows who may see which order: that question stays with you.

[The yard](README.md) · [The portal by hand](PORTAL.md) · [The path](../PATH.md)
