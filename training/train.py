"""Обучение модели букв ASL для signtrain.

Запуск:  python training/train.py [путь к keypoint.csv]
Результат: training/model.json (+ точность на обычном и на «искажённом» тесте).
Потом:    python training/embed_model.py  — вставляет модель в index.html.
"""
import numpy as np, json, time, sys, csv, pathlib
from sklearn.neural_network import MLPClassifier
from sklearn.model_selection import train_test_split
rng=np.random.default_rng(0)
# keypoint.csv из https://github.com/Muhib-Mehdi/ASL-Recognition-System (MIT):
#   git clone --depth 1 https://github.com/Muhib-Mehdi/ASL-Recognition-System data/upstream
CSV = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "data/upstream/model/keypoint_classifier/keypoint.csv")
rows = [list(map(float, r)) for r in csv.reader(open(CSV)) if len(r) == 43]   # метка + 21 точка (x, y)
a = np.array(rows); y = a[:, 0].astype(int); X = a[:, 1:].reshape(-1, 21, 2)
L="ABCDEFGHIJKLMNOPQRSTUVWXYZ"; MERGE={'P':'K','Q':'G','H':'U'}
CLS=[c for c in L if c not in MERGE]
yl=np.array([CLS.index(MERGE.get(L[i],L[i])) for i in y])
FINGERS=[[1,2,3,4],[5,6,7,8],[9,10,11,12],[13,14,15,16],[17,18,19,20]]

def canon(P):
    P=P-P[:,:1]
    ang=np.arctan2(P[:,9,1],P[:,9,0]); r=-np.pi/2-ang
    c,s=np.cos(r)[:,None],np.sin(r)[:,None]
    x=P[...,0]*c-P[...,1]*s; yy=P[...,0]*s+P[...,1]*c
    sc=np.hypot(P[:,9,0],P[:,9,1])[:,None]; x/=sc; yy/=sc
    flip=(x[:,5]>x[:,17])[:,None]; x=np.where(flip,-x,x)
    return np.stack([x,yy],-1).reshape(len(P),-1)

def upright(P):
    """повернуть так, чтобы средний палец смотрел вверх (без масштаба) — для «3D» искажений"""
    P=P-P[:,:1]; ang=np.arctan2(P[:,9,1],P[:,9,0]); r=-np.pi/2-ang
    c,s=np.cos(r)[:,None],np.sin(r)[:,None]
    return np.stack([P[...,0]*c-P[...,1]*s,P[...,0]*s+P[...,1]*c],-1)

def distort(P, strength=1.0, signer=True):
    """имитация другого ракурса и другой руки"""
    Q=upright(P).copy(); n=len(Q); sc=np.abs(Q).max(axis=(1,2),keepdims=True)
    yaw=np.cos(np.radians(rng.uniform(0,50*strength,(n,1))))      # поворот вокруг вертикали — сжатие по x
    pitch=np.cos(np.radians(rng.uniform(0,35*strength,(n,1))))    # наклон к/от камеры — сжатие по y
    Q[...,0]*=yaw; Q[...,1]*=pitch
    sh=rng.normal(0,.12*strength,(n,1)); Q[...,0]+=sh*Q[...,1]    # перспективный сдвиг
    if signer:   # другая рука: длина пальцев ±12%, ширина ладони ±10%
        for f in FINGERS:
            k=1+rng.normal(0,.12*strength,(n,1,1)); base=Q[:,f[0]:f[0]+1]
            Q[:,f]=base+(Q[:,f]-base)*k
        Q[...,0]*=1+rng.normal(0,.08*strength,(n,1))
    Q+=rng.normal(0,.015*strength,Q.shape)*sc
    th=np.radians(rng.normal(0,15,(n,1)))                          # наклон в плоскости (канон уберёт)
    c,s=np.cos(th),np.sin(th); Q=np.stack([Q[...,0]*c-Q[...,1]*s,Q[...,0]*s+Q[...,1]*c],-1)
    flip=rng.random((n,1))<.5; Q[...,0]=np.where(flip,-Q[...,0],Q[...,0])
    return Q

Xtr, Xte, ytr, yte = train_test_split(X, yl, test_size=.2, random_state=1, stratify=yl)
Fte_clean = canon(Xte)
_r = rng; rng = np.random.default_rng(123); Fte_dist = canon(distort(Xte, 1.0)); rng = _r   # «чужие руки и ракурсы»

# Class "NONE" (not a letter): synthetic open hands made from B samples — fingers spread, thumb out.
# Without it the network has to pick *some* letter for any hand, so an open palm could pass as F.
rng2 = np.random.default_rng(7)
def open_hand(P, spread=1.0, thumb=1.0):
    Q = upright(P[None])[0].copy(); sc = np.abs(Q).max()
    for f, ang in zip(FINGERS[1:], [-14, -3, 8, 20]):
        a = np.radians(ang * spread + rng2.normal(0, 3)); c, s_ = np.cos(a), np.sin(a)
        for j in f:
            d = Q[j] - Q[f[0]]; Q[j] = Q[f[0]] + [d[0] * c - d[1] * s_, d[0] * s_ + d[1] * c]
    side = -1 if Q[5, 0] < Q[17, 0] else 1
    Q[[2, 3, 4]] += np.array([[0.15, 0.0], [0.3, -0.05], [0.45, -0.12]]) * sc * thumb * np.array([side, 1])
    return Q

Bsrc = X[y == L.index("B")]
idx = rng2.choice(len(Bsrc), 2400)
NEG = np.array([open_hand(Bsrc[i], rng2.uniform(0.6, 1.6), rng2.uniform(0.6, 1.3)) for i in idx])
CLS2 = CLS + ["NONE"]; NONE = len(CLS); ntr = 2000
Xtr2 = np.concatenate([Xtr, NEG[:ntr]]); ytr2 = np.concatenate([ytr, np.full(ntr, NONE)])

parts = [Xtr2] + [distort(Xtr2, 1.0) for _ in range(5)]
m = MLPClassifier(hidden_layer_sizes=(160, 96), max_iter=200, n_iter_no_change=12,
                  early_stopping=True, random_state=0, alpha=1e-4)
t = time.time(); m.fit(canon(np.concatenate(parts)), np.tile(ytr2, 6))
Fneg = canon(distort(NEG[ntr:], 1.0))
print("обучено за", round(time.time() - t), "с · точность: обычный тест", round(m.score(Fte_clean, yte), 4),
      "· искажённый тест", round(m.score(Fte_dist, yte), 4),
      "· открытая ладонь -> NONE", round((m.predict(Fneg) == NONE).mean(), 3),
      "· буквы ошибочно NONE", round((m.predict(Fte_dist) == NONE).mean(), 4))

out = pathlib.Path(__file__).with_name("model.json")
json.dump({"classes": CLS2, "merge": MERGE, "W": [w.round(5).tolist() for w in m.coefs_],
           "b": [b.round(5).tolist() for b in m.intercepts_]}, open(out, "w"), separators=(",", ":"))
print("сохранено:", out)
