"""Packs: business modes. A folder with a PACK.md, its own skills and its own commands.

    .root/packs/finance/PACK.md          this project
    ~/.rootcode/packs/finance/PACK.md    everywhere

PACK.md is frontmatter plus an operating brief:

    ---
    name: finance
    title: Root Finance
    description: Business finance and accounting: books, AR/AP, runway, unit economics.
    ---
    You are a finance expert. Keep the books in beancount format ...

Switching packs swaps which skills and commands the model can see and adds the
brief to the system prompt. The harness, the tools and the loop never change.
"""

import os

from .settings import CONFIG, HOME_DIR, save_config, state

DIRS = (".root/packs", os.path.join(HOME_DIR, "packs"))
OFF = ("", "general", "off", "none", "coding", "code")


class Pack:
    def __init__(self, name, title, description, brief, path):
        self.name, self.title, self.description, self.brief, self.path = \
            name, title, description, brief, path


_cache = {}


def folders():
    return [os.path.abspath(DIRS[0]), os.path.expanduser(DIRS[1])]


def find():
    """Every pack Root can see: project packs first, so a project can shadow a user pack by name."""
    from .skills import frontmatter

    roots = folders()
    stamp = tuple(os.path.getmtime(d) if os.path.isdir(d) else 0 for d in roots)
    if _cache.get("key") == (roots, stamp):
        return _cache["packs"]
    found = {}
    for root in roots:
        if not os.path.isdir(root):
            continue
        for entry in sorted(os.listdir(root)):
            path = os.path.join(root, entry, "PACK.md")
            if not os.path.isfile(path):
                continue
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    meta, body = frontmatter(f.read(20000))
            except OSError:
                continue
            name = (meta.get("name") or entry).lower()
            if name not in found:
                found[name] = Pack(name, meta.get("title") or name.title(),
                                   meta.get("description", ""), body.strip(), os.path.dirname(path))
    _cache.update(key=(roots, stamp), packs=list(found.values()))
    return _cache["packs"]


def get(name):
    return next((p for p in find() if p.name == (name or "").lower()), None)


def active():
    return get(state.pack) if getattr(state, "pack", None) else None


def skills_dir(pack):
    return os.path.join(pack.path, "skills")


def commands_dir(pack):
    return os.path.join(pack.path, "commands")


def prompt_section():
    """The pack's operating brief, and the line that keeps it honest about its limits."""
    pack = active()
    if not pack:
        return ""
    others = [p.name for p in find() if p.name != pack.name]
    elsewhere = f" Other modes: {', '.join(others)}." if others else ""
    return (f"Mode: {pack.title}. {pack.description}\n{pack.brief}\n\n"
            "This mode has a focused skill set: use it, and follow its reporting rules. If a task is clearly "
            f"outside this mode, say so in one line and name the mode that fits rather than faking expertise."
            f"{elsewhere}")


def switch(name, persist=True):
    """Turn a pack on, or off with `general`. Returns (pack or None, message)."""
    want = (name or "").strip().lower()
    if want in OFF:
        state.pack = None
        if persist:
            CONFIG["pack"] = None
            save_config()
        return None, "General mode: the full coding skill set is back."
    pack = get(want)
    if not pack:
        names = ", ".join(p.name for p in find()) or "none installed"
        return None, f"No pack named {want}. Available: {names}. Install packs into ~/.rootcode/packs."
    state.pack = pack.name
    if persist:
        CONFIG["pack"] = pack.name
        save_config()
    return pack, f"{pack.title} · {pack.description or 'business mode'}"
