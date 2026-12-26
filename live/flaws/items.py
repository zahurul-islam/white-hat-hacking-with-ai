import sqlite3

def shop():
    db = sqlite3.connect(":memory:")
    db.executescript("""create table items(id integer, name, hidden);
        insert into items values (1, 'Blue mug', 0), (3, 'SECRET', 1);
        create table orders(id integer, owner);
        insert into orders values (1, 'mara'), (2, 'nils');""")
    return db

def items(number):
    query = "select name from items where hidden=0 and id=" + number
    return str(shop().execute(query).fetchall())

def order(number):
    query = "select owner from orders where id=" + number
    return str(shop().execute(query).fetchall())
