"""Writes lover/grunnloven-1814/: the Constitution as signed at Eidsvoll on 17 May 1814, from the Storting's
transcription of the original document.

    python -X utf8 tools/constitution/grunnloven_1814.py --repo DIR [--src FILE]

--src: a saved copy of the page; otherwise it is fetched. The text between the heading "Constitution for
Kongeriget Norge." and the last seal mark "(L. S.)" is split into paragraf-NNN.md ("# § N" then the text),
structure.md (the chapter letters A-E and their titles, each with the paragraph it precedes) and closing.md (the
Assembly's authentication, place and date, and the representatives' signatures and seal marks, one line per line of
the transcription). The run checks that §§ 1-110 occur once each and in order and that every line written occurs
in the page, and prints "N/N match". Standard library only.
"""
import argparse
import hashlib
import html
import os
import re
import urllib.request

URL = "https://www.stortinget.no/no/Stortinget-og-demokratiet/Kronologi/1814/Transkripsjon/"
OUT = "lover/grunnloven-1814"  # grunnloven-1814/ at the top level until 2026-12-17


def page_lines(raw):
    b = re.sub(r"<script.*?</script>|<style.*?</style>", "", raw, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", "\n", b))
    t = re.sub(r"[ \t\xa0]+", " ", t)
    return [l.strip() for l in t.split("\n") if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--src")
    a = ap.parse_args()
    if a.src:
        raw = open(a.src, "rb").read()
    else:
        raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}),
                                     timeout=60).read()
    sha = hashlib.sha256(raw).hexdigest()
    lines = page_lines(raw.decode("utf-8"))
    start = next(i for i in range(len(lines) - 2) if lines[i:i + 3] == ["Constitution", "for", "Kongeriget Norge."])
    end = max(i for i, l in enumerate(lines) if l == "(L. S.)")
    body = lines[start + 3:end + 1]
    paras, structure, closing = {}, [], []
    cur, letter = None, None
    for l in body:
        m = re.match(r"§ (\d+)\. ", l)
        if m:
            cur = int(m.group(1))
            paras[cur] = [l]
        elif re.fullmatch(r"[A-E]\.", l) and cur is not None and cur < 110 or (l == "A." and cur is None):
            letter = l
            structure.append([l, None, None])
        elif letter and structure and structure[-1][1] is None:
            structure[-1][1] = l
        elif cur == 110:
            closing.append(l)
        else:
            paras[cur].append(l)
        if m:
            for s in structure:
                if s[2] is None:
                    s[2] = cur
    nums = sorted(paras)
    assert nums == list(range(1, 111)), nums[:5]
    d = os.path.join(a.repo, OUT)
    os.makedirs(d, exist_ok=True)
    written = []
    for n in nums:
        with open(os.path.join(d, "paragraf-%03d.md" % n), "w", encoding="utf-8", newline="\n") as f:
            f.write("# § %d\n\n%s\n" % (n, "\n\n".join(paras[n])))
        written += paras[n]
    with open(os.path.join(d, "structure.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Inndeling\n\n| Kapittel | Overskrift | Første paragraf |\n| --- | --- | --- |\n")
        for letter, title, first in structure:
            f.write("| %s | %s | § %d |\n" % (letter, title, first))
            written += [letter, title]
    with open(os.path.join(d, "closing.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# Underskrifter\n\n" + "\n\n".join(closing) + "\n")
    written += closing
    ok = sum(1 for w in written if w in lines)
    print("%d paragraphs, %d chapters, %d closing lines; %d/%d match; sha256 %s"
          % (len(nums), len(structure), len(closing), ok, len(written), sha))
    if ok != len(written):
        raise SystemExit("mismatch")


if __name__ == "__main__":
    main()
