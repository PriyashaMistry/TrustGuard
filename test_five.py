from modules.username_search import search_sherlock, search_maigret

usernames = ["elenamarlowe", "zzqxw81734kd", "torvalds", "john", "_priyasham._"]

for u in usernames:
    s = search_sherlock(u)
    m = search_maigret(u)
    print(f"{u} | Sherlock {s['count']} | Maigret {len(m['hits'])} | rc {m['returncode']}")