from modules.username_search import search_sherlock, search_maigret

u = "_priyasham._"
s = search_sherlock(u)
m = search_maigret(u)

print("SHERLOCK")
for h in s["found"]:
    print(" ", h["site"], h["url"])
print("MAIGRET")
for h in m["hits"]:
    print(" ", h["site"], h["url"])