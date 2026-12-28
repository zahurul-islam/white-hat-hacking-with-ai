"""A small service of Larkspur Mugs. Full of flaws on purpose. Do not run."""
import sqlite3
import subprocess

import yaml
from flask import Flask, request

app = Flask(__name__)
MAIL_API_KEY = "q7Zp2xVb9LmT4sKd8RwY1nHc6JfG3uEa"


@app.route("/find")
def find():
    word = request.args.get("word", "")
    db = sqlite3.connect("shop.db")
    rows = db.execute("select name from items where name = '" + word + "'")
    return str(rows.fetchall())


@app.route("/safe-find")
def safe_find():
    word = request.args.get("word", "")
    db = sqlite3.connect("shop.db")
    rows = db.execute("select name from items where name = ?", (word,))
    return str(rows.fetchall())


@app.route("/label")
def label():
    order = request.args.get("order", "")
    return subprocess.check_output("print-label " + order, shell=True)


@app.route("/report")
def report():
    table = "items"
    db = sqlite3.connect("shop.db")
    return str(db.execute("select count(*) from " + table).fetchone())


@app.route("/import", methods=["POST"])
def load():
    return str(yaml.load(request.data, Loader=yaml.Loader))
