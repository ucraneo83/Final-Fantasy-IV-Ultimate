"""Propose which FF4 Advance string replaces each SNES dialogue (D4 bootstrap).

The GBA re-authored the event scripts, so there is no exact table to read.
What holds: the GBA text bank lists a scene's strings in the order the SNES
event shows them. This tool aligns every SNES event (its dialogue commands in
order) and every map's NPC dialogue (strings in order) against the GBA text
bank with local alignment (Smith-Waterman), scored on:
  * the speaker sequence (SNES "name「" / "『" (Cecil) / \\charNN; GBA
    "{portrait}{name}:" / "Name:"), with NPC speaker names learned from the
    confident matches (へいし -> Crewman, ...);
  * character names mentioned in the text; proper nouns (a small JP->EN list);
  * the length ratio (English about 1.2-5x the kana).
A GBA string claimed by two SNES strings goes to the better match; the loser
is aligned again. One SNES string can become 2-4 consecutive GBA strings.

The result is a proposal, checked by reading (docs/dialogue_import.md) and
then kept in tools/dlg_map.json (indices only, no text).

Inputs: the ripped SNES text (make rip) and build/gba/text.en.txt (make
gba-text). Output: <out.json> (indices and scores) and <review.txt> (both
texts side by side: copyrighted, keep it under build/).

Usage: python3 -I dlg_align.py <out.json> <review.txt>
"""
import json
import re
import sys
from collections import Counter, defaultdict

RIP = json.load(open("vanilla/ff4-jp-rip.json"))
CT = {}
for t in RIP["textEncoding"]["nullTerminated"]["charTable"]:
    for k, v in RIP["charTable"][t]["char"].items():
        CT[bytes.fromhex(k[2:])] = v
MAXK = max(len(k) for k in CT)

# event command lengths (vanilla/ff4-jp-rip.json scriptEncoding)
EV_LEN = {0xEC: 2, 0xD4: 1, 0xDD: 2, 0xDE: 2, 0xDF: 2, 0xE7: 2, 0xE8: 2, 0xDB: 2, 0xE3: 2,
          0xE4: 2, 0xFD: 2, 0xD6: 1, 0xD5: 1, 0xF0: 2, 0xF1: 2, 0xF6: 2, 0xF8: 2, 0xFF: 1,
          0xE5: 2, 0xE6: 2, 0xDC: 2, 0xE0: 2, 0xE1: 2, 0xF7: 2, 0xFE: 5, 0xEF: 2, 0xD3: 1,
          0xD9: 1, 0xEE: 2, 0xEB: 3, 0xD2: 1, 0xDA: 1, 0xD1: 1, 0xF9: 2, 0xED: 2, 0xEA: 2,
          0xFA: 2, 0xD8: 1, 0xFB: 2, 0xD0: 1, 0xD7: 1, 0xE2: 3, 0xF2: 2, 0xF3: 2, 0xF4: 2,
          0xF5: 2, 0xFC: 2, 0xE9: 2}

# SNES name slots (menu/text/char_name) -> GBA character order (gba_text.py)
SLOT2GBA = [0, 1, 3, 5, 6, 2, 7, 8, 9, 4, 10, 11]
KANA = {"セシル": 0, "カイン": 1, "リディア": 3, "テラ": 5, "ギルバート": 6, "ローザ": 2,
        "ヤン": 7, "パロム": 8, "ポロム": 9, "シド": 4, "エッジ": 10, "フースーヤ": 11}
TERMS = {"バロン": "Baron", "ミシディア": "Mysidia", "クリスタル": "Crystal", "ダムシアン": "Damcyan",
         "ファブール": "Fabul", "トロイア": "Troia", "エブラーナ": "Eblan", "ゾット": "Zot",
         "バブイル": "Babil", "ゴルベーザ": "Golbez", "ミスト": "Mist", "カイポ": "Kaipo",
         "ホブス": "Hobs", "リヴァイアサン": "Leviathan", "ドワーフ": "Dwar", "ジオット": "Giott",
         "ルカ": "Luca", "ルビカンテ": "Rubicante", "カイナッツォ": "Cagnazzo",
         "バルバリシア": "Barbariccia", "スカルミリョーネ": "Scarmiglione", "ゼムス": "Zemus",
         "ゼロムス": "Zeromus", "エンタープライズ": "Enterprise", "ファルコン": "Falcon",
         "ホバー": "overcraft", "ダークエルフ": "Dark Elf", "シルフ": "Sylph", "タイタン": "Titan",
         "オーディン": "Odin", "パラディン": "Paladin", "メテオ": "Meteor", "ミスリル": "Mythril",
         "アガルト": "Agart", "トメラ": "Tomra", "マグマ": "Magma", "アンナ": "Anna",
         "ちょうろう": "Elder", "ルナ": "Lunar", "つき": "moon", "ちてい": "nderworld",
         "くろまどうし": "Black Mage", "しろまどうし": "White Mage", "りゅうきし": "ragoon",
         "あんこくきし": "ark Knight", "デビルロード": "Devil", "ボム": "Bomb", "アダマン": "Adamant",
         "ちきゅう": "lue Planet", "ルビー": "Ruby", "りゅう": "ragon", "ひくうてい": "irship",
         "げんじゅう": "Eidolon", "チョコボ": "hocobo", "おうさま": "Majesty", "へいか": "Majesty",
         "ポーション": "Potion", "ギル": "gil", "ふね": "ship", "どうくつ": "Cave", "とう": "Tower",
         "しろ": "Castle", "やど": "Inn", "ぶき": "eapon", "ぼうぐ": "rmor", "まほう": "agic"}

GAP_SNES, GAP_GBA, MIN_RUN = 0.6, 0.15, 1.0


def decode(b):
    out, i = [], 0
    while i < len(b):
        for n in range(MAXK, 0, -1):
            if b[i:i + n] in CT:
                out.append(CT[b[i:i + n]])
                i += n
                break
        else:
            out.append("{%02x}" % b[i])
            i += 1
    return "".join(out)


def load_asm(path, prefix):
    s = open(path).read()
    out = {}
    for m in re.finditer(prefix + r"_([0-9a-f]{4}):\n((?:\s+\.byte[^\n]*\n)*)", s):
        out[int(m.group(1), 16)] = bytes(int(x, 16) for x in re.findall(r"\$([0-9a-f]{2})", m.group(2)))
    return out


def split_map(b):
    """A map's dialogue block: $00 ends a string unless it is the parameter
    of command $03/$04 (as GetDlgPtr0 skips them)."""
    out, st = [], 0
    for i, x in enumerate(b):
        if x == 0 and not (i > 0 and b[i - 1] in (3, 4)):
            out.append(b[st:i + 1])
            st = i + 1
    return out


def event_refs(b):
    out, i = [], 0
    while i < len(b) and b[i] != 0xFF:
        op = b[i]
        if op in (0xF0, 0xF1, 0xF6, 0xF8, 0xEF, 0xEE):
            p = b[i + 1]
            out.append({0xF0: ("e1", p), 0xF1: ("e1", 256 + p), 0xF8: ("e1", 256 + p),
                        0xF6: ("e2", p), 0xEF: ("map?", p), 0xEE: ("map?", p)}[op])
        i += EV_LEN.get(op, 1)
    return out


def snes_speakers(t):
    sp = []
    for line in t.split("\\n"):
        line = line.lstrip("　")
        if line.startswith("『"):
            sp.append("C0")
            continue
        m = re.match(r"(\\char([0-9a-f]{2})|[^「」『\\]{1,8})「", line)
        if m:
            if m.group(2):
                n = int(m.group(2), 16)
                sp.append("C%d" % SLOT2GBA[n] if n < 12 else "N")
            else:
                k = m.group(1).strip()
                sp.append("C%d" % KANA[k] if k in KANA else "N:" + k)
    return tuple(sp)


def gba_speakers(s):
    sp = []
    for seg in re.split(r"\{16C\}|\{156\}", s):
        seg = re.sub(r"^(\{1(6[D-F]|7[0-9A])\}|\{182\})+", "", seg)
        m = re.match(r"\{(15[89A-F]|16[0-3])\}:", seg)
        if m:
            sp.append("C%d" % (int(m.group(1), 16) - 0x158))
        else:
            m2 = re.match(r"([A-Z][A-Za-z.' ]{0,20}):", seg)
            if m2:
                sp.append("N:" + m2.group(1))
    return tuple(sp)


def snes_feat(b):
    t = decode(b)
    body = re.sub(r"\\char[0-9a-f]{2}「", "", t)
    names = frozenset(SLOT2GBA[int(x, 16)] for x in re.findall(r"\\char([0-9a-f]{2})", body) if int(x, 16) < 12)
    plain = re.sub(r"\\[a-z]+[0-9a-f]*|\\n|\[|\]|\\0", "", t)
    return (snes_speakers(t), names, len(plain), frozenset(v for k, v in TERMS.items() if k in t))


def gba_feat(s):
    body = re.sub(r"\{(15[89A-F]|16[0-3])\}:", "", s)
    names = frozenset(int(x, 16) - 0x158 for x in re.findall(r"\{(15[89A-F]|16[0-3])\}", body))
    plain = re.sub(r"\{[0-9A-F]{3}\}", "", s)
    return (gba_speakers(s), names, len(plain), frozenset(v for v in TERMS.values() if v in s))


def concat(fs):
    return (tuple(x for f in fs for x in f[0]), frozenset().union(*[f[1] for f in fs]),
            sum(f[2] for f in fs), frozenset().union(*[f[3] for f in fs]))


class Aligner:
    def __init__(self, snes, gba):
        self.snes, self.gba = snes, gba                  # key -> bytes, index -> str
        self.fs = {k: snes_feat(b) for k, b in snes.items()}
        self.T = list(range(256, len(gba)))
        self.fg = [gba_feat(gba[t]) for t in self.T]
        self.spk = {}
        self.owner, self.assign = {}, {}

    def tok(self, x, side):
        if side == "s" and x.startswith("N:"):
            return "N:" + self.spk[x[2:]] if x[2:] in self.spk else "N"
        return x

    def spk_sim(self, a, b):
        a = [self.tok(x, "s") for x in a]
        if not a and not b:
            return 0.6
        d = list(range(len(b) + 1))
        for i, x in enumerate(a, 1):
            p, d[0] = d[0], i
            for j, y in enumerate(b, 1):
                c = 0 if x == y else (0.5 if x[0] == "N" and y[0] == "N" and "N" in (x, y) else 1)
                p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + c)
        return 1 - d[-1] / max(len(a), len(b))

    def sim(self, f, g):
        if f is None:
            return 0.1                                   # a map line inside an event
        s = self.spk_sim(f[0], g[0])
        s += 0.3 if f[1] == g[1] else (-0.3 if f[1] ^ g[1] else 0)
        r = g[2] / max(1, f[2])
        s += 0 if 1.2 <= r <= 5 else -0.4
        if f[3] or g[3]:
            s += 0.4 * len(f[3] & g[3]) / len(f[3] | g[3]) - 0.1
        return 2 * s - 1.2

    def local(self, keys):
        fs = [self.fs.get(k) for k in keys]
        n, m = len(keys), len(self.T)
        H = [[0.0] * (m + 1) for _ in range(n + 1)]

        def sc(i, j):
            o = self.owner.get(self.T[j])
            if o is not None and o != keys[i]:
                return -2
            return self.sim(fs[i], self.fg[j])
        best = (0, None)
        for i in range(1, n + 1):
            Hi, Hp = H[i], H[i - 1]
            for j in range(1, m + 1):
                h = Hp[j - 1] + sc(i - 1, j - 1)
                u = Hp[j] - GAP_SNES
                l_ = Hi[j - 1] - GAP_GBA
                if u > h:
                    h = u
                if l_ > h:
                    h = l_
                if h < 0:
                    h = 0
                Hi[j] = h
                if h > best[0]:
                    best = (h, (i, j))
        if not best[1]:
            return 0, []
        i, j = best[1]
        pairs = []
        while i > 0 and j > 0 and H[i][j] > 0:
            if abs(H[i][j] - (H[i - 1][j - 1] + sc(i - 1, j - 1))) < 1e-9:
                pairs.append((i - 1, j - 1))
                i, j = i - 1, j - 1
            elif abs(H[i][j] - (H[i - 1][j] - GAP_SNES)) < 1e-9:
                i -= 1
            else:
                j -= 1
        return best[0], pairs[::-1]

    def rounds(self, sequences, rounds=4):
        for _ in range(rounds):
            proposals = defaultdict(list)
            for seq in sequences:
                todo = [[k for k in seq if k not in self.assign]]
                while todo:
                    run = todo.pop()
                    if not run:
                        continue
                    score, pairs = self.local(run)
                    if score < MIN_RUN or not pairs:
                        continue
                    for a, b in pairs:
                        proposals[self.T[b]].append((self.sim(self.fs.get(run[a]), self.fg[b]), run[a]))
                    todo.append(run[:pairs[0][0]])
                    todo.append(run[pairs[-1][0] + 1:])
            changed = 0
            for t, lst in proposals.items():
                if t in self.owner:
                    continue
                best = {}
                for ps, key in lst:
                    best[key] = max(best.get(key, -9), ps)
                key, ps = max(best.items(), key=lambda x: x[1])
                if key in self.assign:
                    continue
                self.owner[t] = key
                self.assign[key] = (t, ps)
                changed += 1
            if not changed:
                break

    def learn_speakers(self):
        votes = defaultdict(Counter)
        for key, (t, ps) in self.assign.items():
            if ps < 1.2 or key not in self.fs:
                continue
            a, b = self.fs[key][0], self.fg[t - 256][0]
            if len(a) == len(b):
                for x, y in zip(a, b):
                    if x.startswith("N:") and y.startswith("N:"):
                        votes[x[2:]][y[2:]] += 1
        self.spk = {k: c.most_common(1)[0][0] for k, c in votes.items()
                    if c.most_common(1)[0][1] >= 2 or sum(c.values()) == 1}

    def splits(self):
        out = {}
        for key, (t, ps) in self.assign.items():
            if key not in self.fs:
                continue
            ts = [t]
            while ts[-1] + 1 < len(self.gba) and ts[-1] + 1 not in self.owner and len(ts) < 4:
                cur = self.sim(self.fs[key], concat([self.fg[x - 256] for x in ts]))
                nxt = self.sim(self.fs[key], concat([self.fg[x - 256] for x in ts + [ts[-1] + 1]]))
                if nxt > cur + 0.15 and nxt >= 1.0:
                    ts.append(ts[-1] + 1)
                    self.owner[ts[-1]] = key
                else:
                    break
            out[key] = ts
        return out


def main():
    out_json, review = sys.argv[1:3]
    e1 = load_asm("field/text/event_dlg1_jp.asm", "EventDlg1")
    e2 = load_asm("field/text/event_dlg2_jp.asm", "EventDlg2")
    mp = load_asm("field/text/map_dlg_jp.asm", "MapDlg")
    ev = load_asm("field/data/event_script_jp.asm", "EventScript")
    gba = [l.rstrip("\n").split("\t", 1)[1] for l in open("build/gba/text.en.txt", encoding="utf-8")]
    snes = {("e1", i): b for i, b in e1.items()}
    snes.update({("e2", i): b for i, b in e2.items()})
    for m, blk in mp.items():
        for i, b in enumerate(split_map(blk)):
            snes[("map", m, i)] = b
    # sequences: events (map lines inside them are wildcards), then each map
    ev_seqs = []
    for e in sorted(ev):
        seq = []
        for r in event_refs(ev[e]):
            key = r if r[0] != "map?" else ("wild", e, len(seq))
            if key not in seq:
                seq.append(key)
        if seq:
            ev_seqs.append(seq)
    map_seqs = [[("map", m, i) for i in range(len(split_map(blk)))] for m, blk in sorted(mp.items())]
    al = Aligner(snes, gba)
    for _ in range(2):                                   # second pass with learned speakers
        al.owner.clear()
        al.assign.clear()
        al.rounds(ev_seqs)
        al.rounds(map_seqs)
        al.learn_speakers()
    al.owner = {t: k for t, k in al.owner.items() if k[0] != "wild"}
    al.assign = {k: v for k, v in al.assign.items() if k[0] != "wild"}
    spl = al.splits()
    res = {"e1": {}, "e2": {}, "map": {}}
    for key, (t, ps) in sorted(al.assign.items(), key=lambda x: str(x[0])):
        entry = {"gba": spl.get(key, [t]), "score": round(ps, 2)}
        if key[0] == "map":
            res["map"].setdefault(str(key[1]), {})[str(key[2])] = entry
        else:
            res[key[0]][str(key[1])] = entry
    json.dump(res, open(out_json, "w"), indent=0, sort_keys=True)
    with open(review, "w", encoding="utf-8") as f:
        for key in sorted(snes, key=str):
            a = al.assign.get(key)
            ts = spl.get(key, [a[0]]) if a else []
            f.write(f"{key}\t{a[1] if a else '-'}\t{ts}\n  JP: {decode(snes[key])}\n")
            for t in ts:
                f.write(f"  EN[{t}]: {gba[t]}\n")
    n = len(snes)
    print(f"SNES strings {n}, mapped {len(al.assign)}, splits {sum(len(v) > 1 for v in spl.values())}, "
          f"learned speakers {len(al.spk)}")


if __name__ == "__main__":
    main()
