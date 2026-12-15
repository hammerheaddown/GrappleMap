"""Builds wrestle/moves.js from ../GrappleMap.txt.
Keeps GrappleMap's compact base62 pose strings (decoded in the browser),
links moves into a map (which position each move starts and ends in),
and adds wrestling category names.  Run:  python build_moves.py"""
import re, json, math, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', '..', 'GrappleMap.txt')
OUT = os.path.join(HERE, '..', 'moves.js')
D = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"; V = {c: i for i, c in enumerate(D)}
J = ["LeftToe","RightToe","LeftHeel","RightHeel","LeftAnkle","RightAnkle","LeftKnee","RightKnee","LeftHip","RightHip",
     "LeftShoulder","RightShoulder","LeftElbow","RightElbow","LeftWrist","RightWrist","LeftHand","RightHand",
     "LeftFingers","RightFingers","Core","Neck","Head"]
MIRROR = [1,0,3,2,5,4,7,6,9,8,11,10,13,12,15,14,17,16,19,18,20,21,22]
HEAD = 22

def decode(s):
    v = [(V[s[i]] * 62 + V[s[i+1]]) / 1000 for i in range(0, len(s), 2)]
    return [[[v[(p*23+j)*3]-2, v[(p*23+j)*3+1], v[(p*23+j)*3+2]-2] for j in range(23)] for p in range(2)]

def read():
    seqs, desc, buf, cnt, prev = [], [], '', 0, False
    for ln in open(SRC, encoding='utf-8').read().split('\n'):
        if ln.startswith('    '):
            if not prev: seqs.append({'desc': desc, 'enc': []}); desc = []
            buf += ln.strip(); cnt += 1
            if cnt == 4: seqs[-1]['enc'].append(buf); buf = ''; cnt = 0
            prev = True
        else:
            if ln.strip(): desc.append(ln)
            prev = False
    return seqs

def variants(P):
    out = []
    for swap in (False, True):
        Q = [P[1], P[0]] if swap else P
        for mir in (False, True):
            R = [[[-p[MIRROR[j]][0], p[MIRROR[j]][1], p[MIRROR[j]][2]] for j in range(23)] for p in Q] if mir else Q
            h0, h1 = R[0][HEAD], R[1][HEAD]
            a = math.atan2(h1[0]-h0[0], h1[2]-h0[2]); c, s = math.cos(-a), math.sin(-a)
            def tf(p): x, z = p[0]-h0[0], p[2]-h0[2]; return [x*c + z*s, p[1], -x*s + z*c]
            out.append([[tf(p) for p in pl] for pl in R])
    return out

def same(A, B):
    for p in range(2):
        for j in range(23):
            a, b = A[p][j], B[p][j]
            if (a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2 > 0.0016: return False
    return True

CATS = [
 ("Lockups & clinches", ["collar_tie","clinch","body_lock","bodylock","two_on_one","wrist_control","whizzer","underhook","overhook","top_underhook","top_overhook","lockup","tie up","irish_collar","boston_handshake"]),
 ("Takedowns", ["takedown","double_leg","single_leg","double leg","single leg","ankle_pick","ankle pick","trip","duck_under","duck under","knee_pick","snapdown","sprawl","shot"]),
 ("Lifts, carries & throws", ["fireman","carry","throw","te_waza","sutemi_waza","ashi_waza","sacrifice","lift","o-soto","harai","uchi mata","seoi","hip toss","suplex","slam"]),
 ("Headlocks", ["headlock","head lock","front_headlock","front headlock","guillotine","darce","chancery","head_grind"]),
 ("Submissions", ["armbar","arm bar","kimura","triangle","rear_naked_choke","choke","omoplata","monoplata","knee_bar","kneebar","heel_hook","toehold","toe hold","neck_crank","shoulder_lock","americana","arm_choke","crucifix"]),
 ("Pins & mat control", ["side_control","side ctrl","side control","mount","north_south","knee_on_belly","cradle","back","seatbelt","turtle","leg_ride","crab_ride","knee_pin","hip_pin","shoulder_pin"]),
 ("Guard (bottom)", ["guard","butterfly","x_guard","de la riva","lasso","lockdown","half_guard","deep_half","50_50"]),
 ("Standing", ["standing"]),
]

def main():
    seqs = read()
    ends = []  # (seq index, 0=start/1=end, decoded)
    for i, s in enumerate(seqs):
        ends.append((i, 0, decode(s['enc'][0]))); ends.append((i, 1, decode(s['enc'][-1])))
    # group endpoints into map positions
    nodes = []   # list of canonical poses (variant 0)
    buckets = collections.defaultdict(list)
    ep_node = {}
    for i, w, P in ends:
        vs = variants(P)
        h = P[0][HEAD]; g = P[1][HEAD]
        key = round(math.dist(h, g) / 0.04)
        found = None
        for k in (key-1, key, key+1):
            for nid in buckets[k]:
                if any(same(v, nodes[nid]) for v in vs): found = nid; break
            if found is not None: break
        if found is None:
            found = len(nodes); nodes.append(vs[0]); buckets[key].append(found)
        ep_node[(i, w)] = found
    node_name = {}; node_tags = collections.defaultdict(set)
    for i, s in enumerate(seqs):
        name = s['desc'][0].replace('\\n', ' ') if s['desc'] else '?'
        tags = set(t for l in s['desc'] if l.startswith('tags:') for t in l[5:].split())
        if len(s['enc']) == 1:
            n = ep_node[(i, 0)]; node_name.setdefault(n, name); node_tags[n] |= tags
    moves = []
    for i, s in enumerate(seqs):
        name = s['desc'][0].replace('\\n', ' ') if s['desc'] else '?'
        own = set(t for l in s['desc'] if l.startswith('tags:') for t in l[5:].split())
        props = [p for l in s['desc'] if l.startswith('properties:') for p in l[11:].split()]
        refs = [l[4:].strip() for l in s['desc'] if l.startswith('ref:')]
        a, b = ep_node[(i, 0)], ep_node[(i, 1)]
        tags = own | node_tags[a] | node_tags[b]
        low = name.lower()
        cats = [c for c, kws in CATS if any((k in tags) or re.search(r'\b' + re.escape(k.replace('_', ' ')) + r'\b', low) for k in kws)]
        moves.append({'n': name, 'k': 'pos' if len(s['enc']) == 1 else 'move', 't': sorted(tags), 'c': cats,
                      'p': props, 'r': refs[:3], 'a': a, 'b': b, 'f': s['enc']})
    data = {'joints': J, 'cats': [c for c, _ in CATS],
            'nodes': [{'n': node_name.get(n, ''), 't': sorted(node_tags[n])} for n in range(len(nodes))],
            'moves': moves}
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('// Built from GrappleMap.txt (public domain) by wrestle/tools/build_moves.py\n')
        f.write('window.WM_DATA=' + json.dumps(data, separators=(',', ':')) + ';\n')
    print('moves', sum(m['k'] == 'move' for m in moves), 'positions', sum(m['k'] == 'pos' for m in moves), 'map points', len(nodes),
          'size MB', round(os.path.getsize(OUT) / 1e6, 2))
    print(collections.Counter(c for m in moves for c in m['c']))
main()
