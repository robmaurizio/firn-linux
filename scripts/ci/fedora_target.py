#!/usr/bin/env python3
"""Decide which Fedora release Firn builds on, with a hold after each new release.

State lives in ci/fedora-hold.json:
  current         the Fedora release Firn is built on today
  candidate       a newer stable release that has been seen but is still on hold
  candidate_seen  the date (America/Chicago) the candidate was first seen as stable
  hold_days       how long to wait before switching

"Stable" means Fedora lists a Kinoite download for it with a plain version number
in https://fedoraproject.org/releases.json (betas show up as "46 Beta" and are
ignored). The clock starts the first time a build sees it.

Modes:
  decide   (default) print current/target/candidate as KEY=VALUE lines and update
           the state file if a new candidate appeared
  promote  after a successful build on the candidate, make it the current release

Anything going wrong while looking up releases falls back to the current release,
so a Fedora website outage never stops builds.
"""
import argparse
import datetime as dt
import json
import re
import sys
import urllib.request
from zoneinfo import ZoneInfo

RELEASES_URL = "https://fedoraproject.org/releases.json"


def today_local(override):
    if override:
        return dt.date.fromisoformat(override)
    return dt.datetime.now(ZoneInfo("America/Chicago")).date()


def load_state(path):
    with open(path) as f:
        state = json.load(f)
    state["current"] = int(state["current"])
    state.setdefault("candidate", None)
    state.setdefault("candidate_seen", None)
    state.setdefault("hold_days", 28)
    return state


def save_state(path, state):
    with open(path, "w") as f:
        json.dump(state, f, indent=2)
        f.write("\n")


def newest_stable_kinoite(releases_file):
    if releases_file:
        with open(releases_file) as f:
            data = json.load(f)
    else:
        req = urllib.request.Request(RELEASES_URL, headers={"User-Agent": "firn-ci"})
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
    versions = [
        int(e["version"])
        for e in data
        if e.get("variant") == "Kinoite" and re.fullmatch(r"\d+", str(e.get("version", "")))
    ]
    if not versions:
        raise ValueError("no stable Kinoite entries found")
    return max(versions)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", default="decide", choices=["decide", "promote"])
    ap.add_argument("--state", default="ci/fedora-hold.json")
    ap.add_argument("--today", help="pretend today is YYYY-MM-DD (testing)")
    ap.add_argument("--releases-file", help="read releases.json from a file (testing)")
    args = ap.parse_args()

    state = load_state(args.state)
    today = today_local(args.today)

    if args.mode == "promote":
        if state["candidate"] is not None:
            state["current"] = int(state["candidate"])
            state["candidate"] = None
            state["candidate_seen"] = None
            save_state(args.state, state)
        print(f"current={state['current']}")
        return 0

    current = state["current"]
    try:
        newest = newest_stable_kinoite(args.releases_file)
    except Exception as e:  # network, JSON, anything: stay put
        print(f"::warning::Could not check Fedora releases ({e}); staying on {current}", file=sys.stderr)
        newest = current

    changed = False
    if newest > current:
        if state["candidate"] is None or int(state["candidate"]) != newest:
            state["candidate"] = newest
            state["candidate_seen"] = today.isoformat()
            changed = True
    elif state["candidate"] is not None and int(state["candidate"]) <= current:
        state["candidate"] = None
        state["candidate_seen"] = None
        changed = True

    target = current
    release_on = ""
    if state["candidate"] is not None:
        seen = dt.date.fromisoformat(state["candidate_seen"])
        release_on = (seen + dt.timedelta(days=int(state["hold_days"]))).isoformat()
        if today >= seen + dt.timedelta(days=int(state["hold_days"])):
            target = int(state["candidate"])

    if changed:
        save_state(args.state, state)

    print(f"current={current}")
    print(f"target={target}")
    print(f"candidate={state['candidate'] or ''}")
    print(f"hold_until={release_on}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
