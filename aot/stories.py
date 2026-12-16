#!/usr/bin/env python3
"""Deterministic long histories; the engine, not this generator, decides permissions."""
import argparse
import json
from pathlib import Path
import random


def snake(events):
    ids = {e: i for i, e in enumerate(events)}
    cycle = [(x, 1) for x in range(1, 9)]
    for y in range(2, 9):
        cycle += [(x, y) for x in (range(8, 1, -1) if y % 2 == 0 else range(2, 9))]
    cycle += [(1, y) for y in range(8, 1, -1)]
    assert len(set(cycle)) == 64
    assert all(abs(a[0]-b[0])+abs(a[1]-b[1]) == 1 for a, b in zip(cycle, cycle[1:] + cycle[:1]))
    stories, descriptions = [], []
    for seed in range(16):
        rng = random.Random(971 + seed)
        path = cycle[::-1] if seed & 1 else cycle[:]
        path = [(9-x if seed & 2 else x, 9-y if seed & 4 else y) for x, y in path]
        if seed & 8:
            path = [(y, x) for x, y in path]
        def event(name, point):
            return ids[f"{name} {point[0]} {point[1]}"]
        story = [ids["start"], ids["start"], event("go", path[0])]
        for i in range(1, 20):
            # Each eat resets every food counter, and its own age; grows the threshold.
            story += [event("flower", path[i]), event("flower", path[i]), event("go", path[i]),
                      event("eat", path[i]), event("go", path[i])]
        for i in range(20, 20 + 64 * 32):
            story.append(event("go", path[i % 64]))
            if i % 7 == 0:
                story += [ids["start"], event("go", path[i % 64]), event("eat", path[(i+1) % 64])]
            if i % 11 == 0:
                # Nonadjacent moves and an invalid event are guaranteed refusals.
                story += [event("go", path[(i+32) % 64]), -1, len(events)]
        # A separate arbitrary suffix may place food or get stuck; both are tested.
        story += [rng.randrange(len(events)) for _ in range(256)]
        stories.append(story)
        descriptions.append({"seed": seed, "targetLength": 20, "laps": 32, "attempts": len(story)})
    return stories, descriptions


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    meta = json.loads((args.out / "manifest.json").read_text())
    stories, descriptions = snake(meta["events"])
    (args.out / "histories.txt").write_text("\n".join(" ".join(map(str, s)) for s in stories) + "\n")
    (args.out / "histories.json").write_text(json.dumps(descriptions, indent=2) + "\n")
    print(json.dumps({"histories": len(stories), "attempts": sum(map(len, stories))}))


if __name__ == "__main__":
    main()
