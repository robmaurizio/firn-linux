#!/usr/bin/env python3
"""Write the GitHub release notes for a Firn build.

Inputs are package manifests made with:
  rpm -qa --qf '%{NAME}.%{ARCH}\t%{EPOCH}:%{VERSION}-%{RELEASE}\n' | sed 's/\t(none):/\t/' | sort
"""
import argparse
import sys


def read_manifest(path):
    pkgs = {}
    if not path:
        return pkgs
    with open(path) as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or "\t" not in line:
                continue
            key, ver = line.split("\t", 1)
            pkgs[key] = ver
    return pkgs


def base_name(key):
    return key.rsplit(".", 1)[0]


def read_watchlist(path):
    names = []
    with open(path) as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                names.append(line)
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--fedora", required=True)
    ap.add_argument("--prev-version", default="")
    ap.add_argument("--prev-fedora", default="")
    ap.add_argument("--old", help="previous release's packages.txt (omit on first release)")
    ap.add_argument("--new", required=True)
    ap.add_argument("--watchlist", required=True)
    ap.add_argument("--commits", help="file with one commit subject per line")
    ap.add_argument("--tagline", default="Solid ground, quietly ready.")
    ap.add_argument("--fell-back", default="false")
    ap.add_argument("--held", default="", help="Fedora release currently on hold")
    ap.add_argument("--hold-until", default="")
    args = ap.parse_args()

    old = read_manifest(args.old)
    new = read_manifest(args.new)
    first = not args.old

    out = []
    w = out.append
    w(f"*{args.tagline}*")
    w("")

    if args.prev_fedora and args.prev_fedora != args.fedora:
        w(f"> [!IMPORTANT]")
        w(f"> **New Fedora release: {args.prev_fedora} → {args.fedora}.** "
          f"This is a major upgrade. Read the notes below before you update, "
          f"and pin your current deployment first (`sudo ostree admin pin 0`).")
        w("")
    if args.fell_back == "true":
        w(f"> [!WARNING]")
        w(f"> The build on Fedora {args.held} failed, so this release stays on Fedora {args.fedora}. "
          f"The next scheduled build tries {args.held} again.")
        w("")
    elif args.held and args.held != args.fedora:
        w(f"> [!NOTE]")
        w(f"> Fedora {args.held} is out. Firn stays on {args.fedora} until {args.hold_until}.")
        w("")

    if first:
        w(f"First Firn release. {len(new)} packages.")
        w("")
        print("\n".join(out))
        return 0

    added = sorted(k for k in new if k not in old)
    removed = sorted(k for k in old if k not in new)
    changed = sorted(k for k in new if k in old and new[k] != old[k])

    # Highlights
    watch = read_watchlist(args.watchlist)
    hl = []
    for name in watch:
        keys = [k for k in new if base_name(k) == name] or [k for k in old if base_name(k) == name]
        for k in sorted(keys):
            o, n = old.get(k), new.get(k)
            if o == n:
                continue
            if o and n:
                hl.append(f"- **{name}** {o} → {n}")
            elif n:
                hl.append(f"- **{name}** added ({n})")
            else:
                hl.append(f"- **{name}** removed (was {o})")
    w("### Highlights")
    w("")
    if hl:
        out.extend(hl)
    else:
        w("Nothing on the watchlist changed.")
    w("")

    if args.commits:
        with open(args.commits) as f:
            commits = [c.strip() for c in f if c.strip()]
        if commits:
            w("### Your changes")
            w("")
            out.extend(f"- {c}" for c in commits)
            w("")

    w(f"### Packages: {len(changed)} updated, {len(added)} added, {len(removed)} removed")
    w("")
    if changed or added or removed:
        w("<details><summary>Full package diff</summary>")
        w("")
        w("```")
        for k in changed:
            w(f"~ {k}  {old[k]} → {new[k]}")
        for k in added:
            w(f"+ {k}  {new[k]}")
        for k in removed:
            w(f"- {k}  {old[k]}")
        w("```")
        w("")
        w("</details>")
        w("")
    if args.prev_version:
        w(f"Previous release: {args.prev_version}")

    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
