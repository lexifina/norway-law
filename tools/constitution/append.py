"""Append the Grunnlov amendments of 3 November 2026 to lover/grunnloven/ (Bokmål) and lover/grunnlova/ (Nynorsk).

    python -X utf8 tools/constitution/append.py <download dir> [--check] [--commit]

<download dir> holds gjeldende-lover.tar.bz2 and lovtidend-avd1-2026.tar.bz2 from Lovdata's public data
(https://api.lovdata.no/v1/publicData/get/<file>); missing files are fetched. The script prints their sha256.

It renders every paragraph of the consolidated Kongeriket Norges Grunnlov (nl-18140517-000.xml, Bokmål, and
nl-18140517-000-nn.xml, Nynorsk) in the repo's own format: `# § N`, then one line per ledd and one line per list
point (`a) ...`). --check compares the rendering with the files on HEAD and lists the paragraphs that differ; every
difference must be a paragraph the two announcements (FOR-2026-11-20-2434 and -2435, Stortingets vedtak
3. november 2026, in force the same day) amend.

--commit makes one commit per announcement on top of HEAD with git plumbing (a temporary index; the work tree is
not used): -2434 sets § 41, -2435 sets §§ 25, 26 and 75, to the consolidated text in each language where it differs (the
Nynorsk § 75 g already read so); a third commit adds this tool. Author: the
Grunnlovsvedtak, as earlier amendments in this repo; committer: Lexifina; author date noon in Oslo on 2026-11-03;
committer date now (and never before HEAD's). It does not push.
"""
import hashlib
import html.parser
import os
import re
import subprocess
import sys
import tarfile
import time
import urllib.request

API = "https://api.lovdata.no/v1/publicData/get/"
FILES = ("gjeldende-lover.tar.bz2", "lovtidend-avd1-2026.tar.bz2")
LANGS = (("grunnloven", "nl/nl-18140517-000.xml"), ("grunnlova", "nl/nl-18140517-000-nn.xml"))
# Since 2026-12-17 the acts' folders are under lover/ (data/paths.json).
PATH = {"grunnloven": "lover/grunnloven", "grunnlova": "lover/grunnlova"}
ANNOUNCEMENTS = (
    ("2026-11-20-2434", ["41"]),
    ("2026-11-20-2435", ["25", "26", "75"]),
)
IN_FORCE = "2026-11-03"


class Grl(html.parser.HTMLParser):
    """Collect {'§ N': [lines]} from a Lovdata law XML."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.stack, self.cur, self.buf, self.prefix, self.skip, self.head = {}, [], None, "", "", 0, None

    def flush(self):
        text = re.sub(r"\s+", " ", self.buf).strip()
        if text and self.cur:
            self.out[self.cur].append(self.prefix + text)
            self.prefix = ""
        self.buf = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class", "")
        self.stack.append((tag, cls))
        if self.skip:
            self.skip += 1
            return
        if cls in ("changesToParent", "table-of-contents"):
            self.skip = 1
            return
        if cls == "legalArticle":
            self.flush()
            self.cur = None
            self.head = ""
        elif cls == "legalArticleValue":
            self.head = ""
        elif tag in ("ol", "ul") or cls in ("legalP", "listArticle"):
            self.flush()
        elif tag == "li":
            self.flush()
            name = a.get("data-name", "")
            self.prefix = (name[:-1] + ") ") if name.endswith(".") else (name + " " if name else "")

    def handle_endtag(self, tag):
        tag2, cls = self.stack.pop() if self.stack else (tag, "")
        if self.skip:
            self.skip -= 1
            return
        if cls == "legalArticleValue":
            self.cur = re.sub(r"\s+", " ", self.head).strip()
            self.out[self.cur] = []
            self.head = None
        elif cls == "legalArticle":
            self.flush()
            self.cur = None
        elif tag2 in ("ol", "ul", "li") or cls in ("legalP", "listArticle"):
            self.flush()

    def handle_data(self, data):
        if self.skip:
            return
        if self.head is not None and self.stack and self.stack[-1][1] == "legalArticleValue":
            self.head += data
        elif any(c == "legalArticleHeader" for _, c in self.stack):
            return
        elif self.cur:
            self.buf += data


def fname(sec):
    m = re.fullmatch(r"§ (\d+)(?: ?([a-z]))?", sec)
    return "paragraf-%03d%s.md" % (int(m.group(1)), "-" + m.group(2) if m.group(2) else "")


def render(xml):
    p = Grl()
    p.feed(xml)
    return {fname(k): "# %s\n%s\n" % (k, "\n".join(v)) for k, v in p.out.items()
            if v and not (len(v) == 1 and v[0].startswith("(Opphev"))}


def git(*args, inp=None, env=None):
    r = subprocess.run(["git", *args], input=inp, capture_output=True, env=env, check=True)
    return r.stdout.decode().strip()


def load(src):
    shas = {}
    for f in FILES:
        path = os.path.join(src, f)
        if not os.path.exists(path):
            urllib.request.urlretrieve(API + f, path)
        shas[f] = hashlib.sha256(open(path, "rb").read()).hexdigest()
    with tarfile.open(os.path.join(src, FILES[0])) as t:
        texts = {folder: render(t.extractfile(member).read().decode("utf-8")) for folder, member in LANGS}
    return texts, shas


def main():
    src = sys.argv[1]
    texts, shas = load(src)
    for f, h in shas.items():
        print(f, h)
    if "--check" in sys.argv:
        for folder, files in texts.items():
            held = [l.split("\t")[1].rsplit("/", 1)[1] for l in git("ls-tree", "HEAD", PATH[folder] + "/").splitlines()]
            held = [h for h in held if h.startswith("paragraf-")]
            diff = [f for f in held if f not in files or git("show", "HEAD:%s/%s" % (PATH[folder], f)) + "\n" != files[f]]
            extra = [f for f in files if f not in held]
            print(folder, "held", len(held), "rendered", len(files), "differ", diff, "not held", extra)
    if "--commit" in sys.argv:
        head = git("rev-parse", "HEAD")
        floor = int(git("log", "-1", "--format=%ct", head))
        index = os.path.join(git("rev-parse", "--git-dir"), "constitution.index")
        for n, (ref, secs) in enumerate(ANNOUNCEMENTS):
            env = dict(os.environ, GIT_INDEX_FILE=index)
            git("read-tree", head, env=env)
            changed = {}
            for folder in ("grunnloven", "grunnlova"):
                for sec in secs:
                    f = "paragraf-%03d.md" % int(sec)
                    data = texts[folder][f].encode("utf-8")
                    if git("show", "%s:%s/%s" % (head, PATH[folder], f)).encode("utf-8") + b"\n" == data:
                        continue
                    blob = git("hash-object", "-w", "--stdin", inp=data)
                    git("update-index", "--add", "--cacheinfo", "100644,%s,%s/%s" % (blob, PATH[folder], f), env=env)
                    changed.setdefault(folder, []).append("§ " + sec)
            tree = git("write-tree", env=env)
            bm, nn = ", ".join(changed.get("grunnloven", [])), ", ".join(changed.get("grunnlova", []))
            paras = ", ".join("§ " + s for s in secs)
            msg = (
                "Grl. + Grl. (nn): %s (Grunnlovsvedtak 3. november 2026)\n\n"
                "Kunngjøring av Stortingets vedtak 3. november 2026 om endringer i Grunnloven\n\n"
                "Grl., changed: %s\nGrl. (nn), changed: %s\n\n"
                "Text of the changed paragraphs as in force from 2026-11-03, from Lovdata's consolidated\n"
                "Grunnloven (gjeldende-lover.tar.bz2, sha256 %s).\n"
                "tools/constitution/append.py recreates this commit.\n\n"
                "Law: Grunnlovsvedtak 3. november 2026\nKind: law\nKind: constitution\nEnacted: 2026-11-03\n"
                "Published: 2026-11-20\nIn-force: %s\nSource: https://lovdata.no/LTI/forskrift/%s\n"
                "Words-changed: yes\nAffecting: Grl. %s; Grl. (nn) %s\n"
                "Consolidated: https://api.lovdata.no/v1/publicData/get/lovtidend-avd1-2026.tar.bz2#lti/2026/sf-%s.xml\n"
                % (paras, bm, nn or "none", shas[FILES[0]], IN_FORCE, ref, bm, nn or "none",
                   ref.replace("-", "")[:8] + "-" + ref.split("-")[3])
            )
            stamp = max(int(time.time()), floor) + n
            cenv = dict(os.environ, GIT_AUTHOR_NAME="Grunnlovsvedtak 3. november 2026",
                        GIT_AUTHOR_EMAIL="for-%s@lovdata.invalid" % ref,
                        GIT_AUTHOR_DATE="%s 12:00:00 +0100" % IN_FORCE,
                        GIT_COMMITTER_NAME="Lexifina", GIT_COMMITTER_EMAIL="norway-law@lexifina.com",
                        GIT_COMMITTER_DATE="%d +0000" % stamp)
            head = git("commit-tree", tree, "-p", head, "-m", msg, env=cenv)
            print(ref, head, changed)
        env = dict(os.environ, GIT_INDEX_FILE=index)
        git("read-tree", head, env=env)
        blob = git("hash-object", "-w", os.path.abspath(__file__).replace("\\", "/"))
        git("update-index", "--add", "--cacheinfo", "100644,%s,tools/constitution/append.py" % blob, env=env)
        stamp = max(int(time.time()), floor) + len(ANNOUNCEMENTS)
        cenv = dict(os.environ, GIT_AUTHOR_NAME="Lexifina", GIT_AUTHOR_EMAIL="norway-law@lexifina.com",
                    GIT_AUTHOR_DATE="%d +0000" % stamp, GIT_COMMITTER_NAME="Lexifina",
                    GIT_COMMITTER_EMAIL="norway-law@lexifina.com", GIT_COMMITTER_DATE="%d +0000" % stamp)
        msg = ("Grunnloven: the tool that adds the amendments of 3 November 2026\n\n"
               "tools/constitution/append.py renders the consolidated Grunnloven from Lovdata's public data, checks it\n"
               "against the files on main and makes the two commits before this one.\n\n"
               "Kind: documentation\n")
        head = git("commit-tree", git("write-tree", env=env), "-p", head, "-m", msg, env=cenv)
        os.remove(index)
        git("update-ref", "refs/heads/main", head)
        print("main", head)


if __name__ == "__main__":
    main()
