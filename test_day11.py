from modules.username_search import (search_sherlock, search_maigret, parse_sherlock, parse_maigret,
merge_results)

def run(u):
    s = parse_sherlock(search_sherlock(u)["raw_output"], u)
    m = parse_maigret(search_maigret(u)["report"], u)
    merged = merge_results(s, m)
    res = merged["results"]
    keys = [r["platform"].lower() for r in res]
    both = [r["platform"] for r in res if len(r["found_by"]) == 2]
    print(u, "| Sherlock", len(s["results"]), "| Maigret",
    len(m["results"]), "| merged", len(res))
    print(" found by both:", both)
    print(" duplicates:", len(keys) - len(set(keys)))
    for r in res:
        if not r["low_confidence"] and u.startswith("zzq"):
            print(" NOT FLAGGED:", r["platform"], r["url"])
run("elenamarlowe")
run("zzqxw81734kd")