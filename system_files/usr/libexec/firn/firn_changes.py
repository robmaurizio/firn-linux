#!/usr/bin/env python3
"""What changed between two Firn builds, sorted by how much it matters.

Shared by CI (scripts/ci/release_notes.py writes each release's notes) and by
firn-news on the machine (one combined summary since the booted version), so
the categories below live in one place.

Package manifests are the `packages.txt` attached to every release:
  NAME.ARCH<TAB>[EPOCH:]VERSION-RELEASE   one per line, sorted

The repo's own lists (packages.txt, flatpaks.txt in git) are read separately,
so packages you add or remove show up under "Firn changes" even when Fedora
already ships them.
"""
import re

# ---------------------------------------------------------------------------
# Important updates. First match wins, so order matters. Each item names a
# representative package whose version is shown, and the other packages that
# move with it (counted, not listed). Extra names from ci/release-watchlist.txt
# are added as their own items under "Also watched".
# ---------------------------------------------------------------------------
KERNEL_NOTES = "https://kernelnewbies.org/Linux_{mm}"
PLASMA_NOTES = "https://kde.org/announcements/plasma/{major}/{v}/"
FRAMEWORKS_NOTES = "https://kde.org/announcements/frameworks/{major}/{v}/"
GEAR_NOTES = "https://kde.org/announcements/gear/{v}/"
MESA_NOTES = "https://docs.mesa3d.org/relnotes/{v}.html"

PLASMA_NAMES = {
    "kwin", "kwin-common", "kwin-libs", "kscreen", "kscreenlocker", "powerdevil",
    "breeze", "breeze-cursor-theme", "breeze-gtk", "kde-gtk-config", "kdecoration",
    "kglobalacceld", "kpipewire", "kwayland", "layer-shell-qt", "libkscreen",
    "libplasma", "polkit-kde", "xdg-desktop-portal-kde", "systemsettings",
    "kinfocenter", "kmenuedit", "ksystemstats", "libksysguard", "milou",
    "oxygen-sounds", "bluedevil", "kactivitymanagerd", "kde-cli-tools",
    "kgamma", "khotkeys", "kwrited", "ocean-sound-theme", "print-manager",
    "qqc2-breeze-style", "sddm-kcm", "aurorae", "discover",
    "flatpak-kcm", "kde-settings", "kdeplasma-addons",
}

SECTIONS = [
    ("Kernel and hardware", [
        dict(label="Kernel", rep="kernel", prefixes=["kernel"], notes="kernel"),
        dict(label="v4l2loopback (OBS virtual camera)", rep="v4l2loopback",
             prefixes=["v4l2loopback", "kmod-v4l2loopback", "akmod-v4l2loopback"],
             always=True),
        dict(label="Firmware", rep="linux-firmware", prefixes=["linux-firmware"],
             suffixes=["-firmware"]),
    ]),
    ("Desktop", [
        dict(label="KDE Plasma", rep="plasma-workspace", prefixes=["plasma"],
             names=PLASMA_NAMES, notes="plasma"),
        dict(label="KDE Frameworks", rep="kf6-kcoreaddons", prefixes=["kf6-"],
             notes="frameworks"),
        dict(label="KDE apps (Gear)", rep="dolphin", same_version=True, notes="gear"),
        dict(label="Qt", rep="qt6-qtbase", prefixes=["qt6-"]),
    ]),
    ("Wayland and graphics", [
        dict(label="Mesa", rep="mesa-dri-drivers", prefixes=["mesa-"], notes="mesa"),
        dict(label="Wayland", rep="libwayland-client", prefixes=["libwayland-", "wayland-"]),
        dict(label="Xwayland", rep="xorg-x11-server-Xwayland"),
        dict(label="PipeWire", rep="pipewire", prefixes=["pipewire", "wireplumber"]),
        dict(label="Desktop portals", rep="xdg-desktop-portal", prefixes=["xdg-desktop-portal"]),
        dict(label="libinput", rep="libinput"),
    ]),
    ("System", [
        dict(label="systemd", rep="systemd", prefixes=["systemd"]),
        dict(label="rpm-ostree", rep="rpm-ostree", prefixes=["rpm-ostree", "ostree", "bootc"]),
        dict(label="Flatpak", rep="flatpak", prefixes=["flatpak"]),
        dict(label="NetworkManager", rep="NetworkManager", prefixes=["NetworkManager"]),
        dict(label="Podman", rep="podman", prefixes=["podman", "crun", "containers-common"]),
        dict(label="SELinux policy", rep="selinux-policy", prefixes=["selinux-policy"]),
        dict(label="glibc", rep="glibc", prefixes=["glibc"]),
        dict(label="Boot (GRUB, shim, dracut)", rep="grub2-common",
             prefixes=["grub2", "shim", "dracut"]),
        dict(label="firewalld", rep="firewalld", prefixes=["firewalld"]),
    ]),
    ("Security-sensitive", [
        dict(label="OpenSSL", rep="openssl-libs", prefixes=["openssl"]),
        dict(label="OpenSSH", rep="openssh", prefixes=["openssh"]),
        dict(label="sudo", rep="sudo", prefixes=["sudo"]),
        dict(label="GnuTLS", rep="gnutls", prefixes=["gnutls"]),
        dict(label="NSS", rep="nss", prefixes=["nss"]),
        dict(label="polkit", rep="polkit", prefixes=["polkit"]),
        dict(label="Kerberos", rep="krb5-libs", prefixes=["krb5"]),
        dict(label="CA certificates", rep="ca-certificates"),
        dict(label="curl", rep="libcurl", prefixes=["curl", "libcurl"]),
        dict(label="GnuPG", rep="gnupg2", prefixes=["gnupg2", "gpgme", "libgcrypt"]),
        dict(label="PAM", rep="pam", prefixes=["pam"]),
        dict(label="libssh", rep="libssh", prefixes=["libssh"]),
        dict(label="XML and compression libraries", rep="libxml2",
             names={"expat", "libxml2", "xz", "xz-libs", "zlib-ng-compat", "bzip2-libs",
                    "zstd", "libzstd", "lz4-libs"}),
        dict(label="sqlite", rep="sqlite-libs", prefixes=["sqlite"]),
        dict(label="CUPS", rep="cups", prefixes=["cups"]),
    ]),
]


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------
def parse_manifest(text):
    pkgs = {}
    for line in (text or "").splitlines():
        if "\t" not in line:
            continue
        key, ver = line.split("\t", 1)
        if key.startswith("gpg-pubkey"):
            continue
        pkgs[key.strip()] = ver.strip()
    return pkgs


def parse_list(text):
    """Names from packages.txt / flatpaks.txt: one per line, # comments."""
    names = []
    for line in (text or "").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            names.append(line)
    return names


def base_name(key):
    name = key.rsplit(".", 1)[0]
    # kmod-v4l2loopback-7.3.8-300.fc45.x86_64 -> kmod-v4l2loopback
    m = re.match(r"(kmod-[a-z0-9_-]+?)-\d+\.\d+", name)
    return m.group(1) if m else name


def upstream(ver):
    """1:4.0.3-1.fc45 -> 4.0.3"""
    if not ver:
        return ""
    ver = ver.split(":", 1)[-1]
    return ver.rsplit("-", 1)[0]


def show(old, new):
    """Version change as people read it: upstream versions, or the full
    version-release when only the Fedora rebuild number moved."""
    if old and new:
        o, n = upstream(old), upstream(new)
        if o == n:
            o, n = old.split(":", 1)[-1], new.split(":", 1)[-1]
        return f"{o} → {n}"
    if new:
        return f"added ({upstream(new)})"
    return f"removed (was {upstream(old)})"


def notes_link(kind, old, new):
    o, n = upstream(old), upstream(new)
    if not n or o == n:
        return ""
    parts = n.split(".")
    if kind == "kernel":
        mm = ".".join(parts[:2])
        if ".".join(o.split(".")[:2]) != mm:
            return KERNEL_NOTES.format(mm=mm)
        return ""
    if kind == "plasma":
        return PLASMA_NOTES.format(major=parts[0], v=n)
    if kind == "frameworks":
        v = n if n.count(".") >= 2 else n + ".0"
        return FRAMEWORKS_NOTES.format(major=parts[0], v=v)
    if kind == "gear":
        return GEAR_NOTES.format(v=n)
    if kind == "mesa":
        return MESA_NOTES.format(v=n)
    return ""


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------
def _matches(item, name):
    if name == item["rep"] or name in item.get("names", ()):
        return True
    if any(name.startswith(p) for p in item.get("prefixes", ())):
        return True
    return any(name.endswith(s) for s in item.get("suffixes", ()))


def _rep_versions(item, manifest):
    for key, ver in manifest.items():
        if base_name(key) == item["rep"]:
            return ver
    return ""


def compare(old_manifest, new_manifest, watch_extra=(),
            old_list=(), new_list=(), old_flatpaks=(), new_flatpaks=()):
    """Return a dict describing everything that changed."""
    old, new = old_manifest, new_manifest
    changed = {k for k in set(old) | set(new) if old.get(k) != new.get(k)}

    sections = [(title, [dict(i) for i in items]) for title, items in SECTIONS]
    if watch_extra:
        sections.append(("Also watched", [dict(label=n, rep=n) for n in watch_extra]))

    claimed = set()
    important = []
    for title, items in sections:
        lines = []
        for item in items:
            rep_old, rep_new = _rep_versions(item, old), _rep_versions(item, new)
            if item.get("same_version"):
                # Gear apps share one version number: count every package that
                # moved from the representative's old version to its new one.
                if not rep_new or upstream(rep_old) == upstream(rep_new):
                    continue
                members = {k for k in changed
                           if upstream(old.get(k, "")) == upstream(rep_old)
                           and upstream(new.get(k, "")) == upstream(rep_new)}
            else:
                members = {k for k in changed if _matches(item, base_name(k))}
            members -= claimed
            if not members:
                continue
            claimed |= members
            entry = dict(label=item["label"], related=0, text="", link="")
            if rep_old != rep_new:
                entry["text"] = show(rep_old, rep_new)
                entry["link"] = notes_link(item.get("notes", ""), rep_old, rep_new)
                rep_keys = {k for k in members if base_name(k) == item["rep"]}
                entry["related"] = len(members - rep_keys)
            elif item.get("always") and rep_new:
                # e.g. v4l2loopback rebuilt for a new kernel, same version
                kmods = sorted(k for k in members if k.startswith("kmod-") and k in new)
                kver = ""
                if kmods:
                    m = re.match(r"kmod-[a-z0-9_-]+?-(\d[\w.]*?-\d+)\.", kmods[0])
                    kver = m.group(1) if m else ""
                entry["text"] = (f"{upstream(rep_new)}, rebuilt for kernel {kver}"
                                 if kver else f"{upstream(rep_new)}, rebuilt")
            else:
                entry["text"] = f"{len(members)} related package{'s' if len(members) != 1 else ''} updated"
            lines.append(entry)
        if lines:
            important.append((title, lines))

    # Firn's own lists, straight from the repo
    ol, nl = set(old_list), set(new_list)
    newly_layered = sorted(nl - ol)
    base_names_added = {base_name(k) for k in new if k not in old}
    firn_pkgs = dict(
        added=[(n, n in base_names_added or not old) for n in newly_layered],
        removed=sorted(ol - nl),
    )
    of, nf = set(old_flatpaks), set(new_flatpaks)
    firn_flatpaks = dict(added=sorted(nf - of), removed=sorted(of - nf))

    layered = set(newly_layered) | set(firn_pkgs["removed"])
    rest = sorted(k for k in changed - claimed if base_name(k) not in layered)
    full = dict(
        updated=sorted(k for k in changed if k in old and k in new),
        added=sorted(k for k in changed if k not in old),
        removed=sorted(k for k in changed if k not in new),
    )
    return dict(important=important, firn_pkgs=firn_pkgs, firn_flatpaks=firn_flatpaks,
                other_count=len(rest), full=full, old=old, new=new)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------
class Style:
    def __init__(self, terminal, color):
        self.terminal = terminal
        on = terminal and color
        self.B = "\033[1m" if on else ""
        self.D = "\033[2m" if on else ""
        self.Y = "\033[33m" if on else ""
        self.G = "\033[32m" if on else ""
        self.N = "\033[0m" if on else ""

    def h(self, text):
        return f"{self.B}{self.Y}{text}{self.N}" if self.terminal else f"### {text}"

    def bold(self, text):
        return f"{self.B}{text}{self.N}" if self.terminal else f"**{text}**"

    def link(self, label, url):
        return f"{label} {self.D}{url}{self.N}" if self.terminal else f"[{label}]({url})"


def render(result, *, terminal=False, color=False, full=False, commits=(),
           tagline="", banners=(), first=False, footer=""):
    s = Style(terminal, color)
    out = []
    w = out.append

    if tagline and not terminal:
        w(f"*{tagline}*")
        w("")
    for kind, text in banners:
        if terminal:
            w(f"{s.B}{kind}:{s.N} {text}")
        else:
            w(f"> [!{kind}]")
            w(f"> {text}")
        w("")

    if first:
        w(f"First Firn release. {len(result['new'])} packages.")
        return "\n".join(out)

    # Important
    w(s.h("Important"))
    w("")
    if result["important"]:
        for title, lines in result["important"]:
            w(s.bold(title) if terminal else f"**{title}**")
            for e in lines:
                text = e["text"]
                if e["related"]:
                    text += f" (+{e['related']} related)"
                if e["link"]:
                    text += " · " + s.link("release notes", e["link"])
                w(f"- {s.bold(e['label'])} {text}" if not terminal else f"  - {e['label']}: {text}")
            w("")
    else:
        w("Nothing important changed.")
        w("")

    # Firn changes
    fp, ff = result["firn_pkgs"], result["firn_flatpaks"]
    if fp["added"] or fp["removed"] or ff["added"] or ff["removed"] or commits:
        w(s.h("Firn changes"))
        w("")
        bullet = "  - " if terminal else "- "
        for name, new_to_image in fp["added"]:
            note = "" if new_to_image else " (already in Fedora's image, now kept on purpose)"
            w(f"{bullet}Layered package added: {s.bold(name)}{note}")
        for name in fp["removed"]:
            w(f"{bullet}Layered package removed: {s.bold(name)}")
        for name in ff["added"]:
            w(f"{bullet}Flatpak added to the list: {s.bold(name)} (install with scripts/post-install.sh)")
        for name in ff["removed"]:
            w(f"{bullet}Flatpak dropped from the list: {s.bold(name)}")
        if commits:
            if fp["added"] or fp["removed"] or ff["added"] or ff["removed"]:
                w("")
            w("Commits:" if terminal else "**Commits**")
            for c in commits:
                w(f"{bullet}{c}")
        w("")

    # From Fedora
    full_d = result["full"]
    total = len(full_d["updated"]) + len(full_d["added"]) + len(full_d["removed"])
    w(s.h(f"Packages: {len(full_d['updated'])} updated, {len(full_d['added'])} added, "
          f"{len(full_d['removed'])} removed"))
    w("")
    if result["other_count"]:
        n = result["other_count"]
        w(f"{n} of these {'are' if n != 1 else 'is a'} routine Fedora update{'s' if n != 1 else ''} not listed above.")
        w("")
    # Packages appearing or disappearing is rarer and worth naming outright
    # A kmod rebuilt for a new kernel shows up as removed + added; skip those
    both = {base_name(k) for k in full_d["added"]} & {base_name(k) for k in full_d["removed"]}
    named = False
    for label, keys in (("Added", full_d["added"]), ("Removed", full_d["removed"])):
        names = sorted({base_name(k) for k in keys} - both)
        if names:
            named = True
            shown = ", ".join(names[:12]) + (f" and {len(names) - 12} more" if len(names) > 12 else "")
            w(f"{s.bold(label + ':')} {shown}")
    if named:
        w("")
    if total and (full or not terminal):
        old, new = result["old"], result["new"]
        lines = ([f"~ {k}  {old[k]} → {new[k]}" for k in full_d["updated"]]
                 + [f"+ {k}  {new[k]}" for k in full_d["added"]]
                 + [f"- {k}  {old[k]}" for k in full_d["removed"]])
        if terminal:
            out.extend(f"  {l}" for l in lines)
        else:
            w("<details><summary>Full package diff</summary>")
            w("")
            w("```")
            out.extend(lines)
            w("```")
            w("")
            w("</details>")
        w("")
    elif total and terminal:
        w(f"{s.D}Run with --full for every package.{s.N}")
        w("")
    if footer:
        w(footer)
    return "\n".join(out).rstrip() + "\n"
