import json
from modules.username_search import (search_sherlock, search_maigret,
                                     parse_sherlock, parse_maigret)

u = "zzqxw81734kd"
s = parse_sherlock(search_sherlock(u)["raw_output"], u)
m = parse_maigret(search_maigret(u)["report"], u)

print("Sherlock", len(s["results"]), "| Maigret", len(m["results"]))
for r in s["results"] + m["results"]:
    if not r["low_confidence"]:
        print("NOT FLAGGED:", r["platform"], r["url"])