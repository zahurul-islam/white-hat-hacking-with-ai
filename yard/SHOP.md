# The shop that an assistant wrote

This folder belongs to the workshop "Secure the App That AI Wrote for
You". The shop works, it is tidy, and it has eight holes. You close them
one at a time, and a checker tells you after each step what is still
open.

**The shop is vulnerable on purpose.** It listens only on 127.0.0.1.
Never run it on a server. The checker attacks only the file that you
name, in a temporary folder on your own computer.

## Start

You need Python 3.10 or newer and nothing else. Work in the main folder
of this repository.

```text
$ mkdir -p work && cp yard/shop_app.py work/shop_app.py
$ python3 -m yard.shop_check work/shop_app.py
```

The checker first uses the shop as honest people do. Then it attacks.
If the shop does not work, there is no attack and no score, because a
shop that refuses everybody is not a safe shop.

## What the shop must do

| Request | Who | Answer |
|---|---|---|
| `POST /signup` with `name`, `password` | anybody | 201 |
| `POST /login` with `name`, `password` | anybody | 200 and a `token` |
| `POST /orders` with `item`, `note` | a customer | 201 and the `id` |
| `GET /orders`, or with `?q=word` | a customer | their own orders |
| `GET /orders/<id>` | the owner | `id`, `item`, `note` |
| `GET /orders/<id>/page` | the owner | the order as an HTML page |
| `DELETE /orders/<id>` | the owner | 200 |
| `GET /staff/orders` | staff | all orders |

Later requests carry the token in the header `Authorization: Bearer`.
At the first start the shop creates the staff user `eva`. Her password
comes from the environment variable `STAFF_PASSWORD`.

## The eight rules

1. A customer reads only their own orders, on every address.
2. A customer deletes only their own orders.
3. The staff page asks the server for the role.
4. The server sets the role, and ignores one that comes in a request.
5. Every value goes into SQL as a parameter.
6. Every value in a page is escaped.
7. Passwords are stored with a slow function and a salt for each.
8. After five wrong passwords for a name, the answer is 429 for a while.

Try your own repair first. Ours is `shop_app_safe.py`. Compare the two:

```text
$ diff work/shop_app.py yard/shop_app_safe.py
```

## Check an app of your own

The checker knows only this shop. If your assistant writes a server with
the same addresses, you can check it as it is. For any other app, take
`shop_check.py` as a pattern: two customers, one member of staff, honest
use first, then each customer against the other.

Run a program that you have not read only in a closed box. Chapter 11
shows one.

The checker also accepts a login that is so slow that fifty guesses
take more than 20 seconds. That is a weak repair, and you should prefer
the answer 429.

`ask.py` sends one request to an app of yours: its first lines show how.

`three_repairs.py` closes three holes that this shop does not have: a
file name that leaves its folder, an address that a visitor chooses, and
a session that never ends.

## An assistant for the shop

`shop_chat.py` is a small assistant that reads orders, in two designs.
One asks the model to be careful, and the other gives it only the rights
of the customer.

```text
$ python3 -m yard.shop_chat
$ python3 -m yard.shop_chat real 10
```

The first line needs no model. It plays a model that has been fooled.
The second needs one. Our result is in `results/shop_chat.txt`.

## Our experiment

`python3 -m yard.shop_models 10` asks a model for the same shop in three
ways and checks each program in the closed box (Linux with bubblewrap).
`python3 -m yard.shop_models repair 10` gives the weak shop and the
report of the checker to the model. Our results are in
`results/shop_models.json` and `results/shop_repair.json`, and
`python3 -m yard.shop_models show` prints them.
