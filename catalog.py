"""Loopback film catalog, rankings and reminders. All data is fictional."""
import json
import sqlite3
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

TITLES = [(1, "Northbound Echo", "Mystery"), (2, "The Amber Observatory", "Adventure"),
          (3, "After the Crossing", "Mystery"), (4, "Amber Station", "Drama")]


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript("""
        CREATE TABLE IF NOT EXISTS films(id INTEGER PRIMARY KEY,title TEXT,genre TEXT);
        CREATE TABLE IF NOT EXISTS list(film INTEGER PRIMARY KEY,stars INTEGER,due TEXT);
    """)
    db.executemany("INSERT OR IGNORE INTO films VALUES(?,?,?)", TITLES)
    db.commit()
    return db


def catalog(db, route, query=""):
    if not isinstance(query, str) or len(query)>120:
        raise ValueError("Invalid search")
    filters = {"/films":"1", "/ranking":"stars IS NOT NULL", "/reminders":"due IS NOT NULL"}
    if route not in filters:
        raise LookupError("Unknown route")
    order = "due, title" if route == "/reminders" else "stars DESC, title"
    sql = """SELECT id,title,genre,stars,due FROM films LEFT JOIN list ON film=id
             WHERE instr(lower(title || ' ' || genre),lower(?)) AND """
    return [dict(row) for row in db.execute(sql+filters[route]+" ORDER BY "+order,(query.strip(),))]


def update(db, data):
    if not isinstance(data,dict) or set(data) not in ({"id","stars"},{"id","due"}):
        raise ValueError("Supply id and either stars or due")
    key = "stars" if "stars" in data else "due"
    value, film = data[key], data["id"]
    if type(film) is not int or film not in {t[0] for t in TITLES}:
        raise LookupError("Unknown film")
    if key == "stars" and value is not None and (type(value) is not int or not 1<=value<=5):
        raise ValueError("Stars must be 1 to 5")
    if key == "due" and value is not None:
        if not isinstance(value,str) or date.fromisoformat(value).isoformat()!=value:
            raise ValueError("Expected YYYY-MM-DD")
    with db:
        db.execute(f"INSERT INTO list(film,{key}) VALUES(?,?) ON CONFLICT(film) DO UPDATE SET {key}=excluded.{key}",(film,value))
    return {"saved":film}


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, result):
        payload=json.dumps(result).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        url=urlsplit(self.path)
        try:
            self.reply(200,catalog(self.server.db,url.path,parse_qs(url.query).get("q",[""])[0]))
        except LookupError:
            self.reply(404,{"routes":["/films","/ranking","/reminders"]})
        except ValueError:
            self.reply(400,{"error":"Search up to 120 characters"})

    def do_POST(self):
        if self.path!="/list":
            return self.reply(404,{})
        if self.headers.get_content_type()!="application/json" or self.headers.get("Origin"):
            return self.reply(415,{})
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=2048:
                return self.reply(413,{})
            self.reply(200,update(self.server.db,json.loads(self.rfile.read(size))))
        except (ValueError,RecursionError):
            self.reply(400,{"error":"Check fields and their values"})
        except LookupError:
            self.reply(404,{"error":"Unknown film"})


if __name__=="__main__":
    with HTTPServer(("127.0.0.1",8090),Handler) as server:
        server.db=connect("demo.db")
        try:
            server.serve_forever()
        finally:
            server.db.close()
