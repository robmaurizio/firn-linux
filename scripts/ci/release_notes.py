#!/usr/bin/env python3
"""Write the GitHub release notes for a Firn build.

Thin wrapper for CI: reads the package manifests and the repo's own lists
(packages.txt, flatpaks.txt at the previous release tag and at HEAD, via git),
then renders with the shared module that firn-news also uses:
system_files/usr/libexec/firn/firn_changes.py

Manifests are made with:
  rpm -qa --qf '%{NAME}.%{ARCH}\t%{EPOCH}:%{VERSION}-%{RELEASE}\n' | sed 's/\t(none):/\t/' | sort
"""
import argparse
import pathlib
import subprocess
import sys

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "system_files/usr/libexec/firn"))
import firn_changes as fc  # noqa: E402


def read(path):
    if not path:
        return ""
    with open(path) as f:
        return f.read()


def git_show(ref, path):
    """File contents at a git ref, or '' if the ref or file doesn't exist."""
    if not ref:
        return ""
    r = subprocess.run(["git", "-C", str(REPO), "show", f"{ref}:{path}"],
                       capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--fedora", required=True)
    ap.add_argument("--prev-version", default="")
    ap.add_argument("--prev-fedora", default="")
    ap.add_argument("--old", help="previous release's packages.txt (omit on first release)")
    ap.add_argument("--new", required=True)
    ap.add_argument("--watchlist", help="extra package names to always call out")
    ap.add_argument("--commits", help="file with one commit subject per line")
    ap.add_argument("--tagline", default="Solid ground, quietly ready.")
    ap.add_argument("--fell-back", default="false")
    ap.add_argument("--held", default="", help="Fedora release currently on hold")
    ap.add_argument("--hold-until", default="")
    args = ap.parse_args()

    banners = []
    if args.prev_fedora and args.prev_fedora != args.fedora:
        banners.append(("IMPORTANT",
            f"**New Fedora release: {args.prev_fedora} → {args.fedora}.** This is a major "
            f"upgrade. Read the notes below before you update, and pin your current "
            f"deployment first (`sudo ostree admin pin 0`)."))
    if args.fell_back == "true":
        banners.append(("WARNING",
            f"The build on Fedora {args.held} failed, so this release stays on Fedora "
            f"{args.fedora}. The next scheduled build tries {args.held} again."))
    elif args.held and args.held != args.fedora:
        banners.append(("NOTE",
            f"Fedora {args.held} is out. Firn stays on {args.fedora} until {args.hold_until}."))

    new = fc.parse_manifest(read(args.new))
    if not args.old:
        print(fc.render(dict(new=new), tagline=args.tagline, banners=banners, first=True))
        return 0

    extra = fc.parse_list(read(args.watchlist)) if args.watchlist else []
    commits = []
    if args.commits:
        commits = [c.strip() for c in read(args.commits).splitlines() if c.strip()]

    lists = {}
    for name in ("packages.txt", "flatpaks.txt"):
        before, after = git_show(args.prev_version, name), git_show("HEAD", name)
        # No previous copy (tag missing): don't report the whole list as new
        lists[name] = (fc.parse_list(before or after), fc.parse_list(after))
    result = fc.compare(
        fc.parse_manifest(read(args.old)), new, watch_extra=extra,
        old_list=lists["packages.txt"][0], new_list=lists["packages.txt"][1],
        old_flatpaks=lists["flatpaks.txt"][0], new_flatpaks=lists["flatpaks.txt"][1],
    )
    footer = f"Previous release: {args.prev_version}" if args.prev_version else ""
    print(fc.render(result, commits=commits, tagline=args.tagline, banners=banners,
                    footer=footer), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
