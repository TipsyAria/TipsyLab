"""谎言的代价 v0.5 ｜ Python 3.9+ 标准库。运行 python verify_v05.py，勿用 -O。
复算编码、许可清单、匹配、共享随机位及得分构造。数值核对不替代论文的上界证明。
"""
from collections import Counter
from itertools import product, combinations
from fractions import Fraction as F
from math import comb

# 0 表示 K，1 表示 A。模 6 计算时先还原 1 至 13 的点数。
hands = list(product(range(13), repeat=3))
zero = [h for h in hands if sum(h) % 13 == 0]
assert len(hands) == 2197 and len(zero) == 169

def single(h, channel):
    """六个通道按 0...5 依次为 X左、X右、Y左、Y右、Z左、Z右。"""
    i = channel // 2
    return channel, h[:i] + h[i+1:]

def six(h):
    r = sum(x or 13 for x in h) % 6
    # 论文的模 6 编码按 X左 Y左 Z左 X右 Y右 Z右 排列。
    return single(h, 2*(r % 3) + r//3)

def ordinary(h):
    r = sum(h) % 13
    assert r != 0
    return single(h, (r-1)//2)

def coin(h, bit):
    # 减 3 等价于将三元组平移至 {3,4,5}。
    r = (sum(h)-3*bit) % 13
    return single(h, 0 if r < 3 else 1 + (r-3)//2)

def histogram(seq):
    return Counter(Counter(seq).values())

assert histogram(map(six,hands)) == {2:845, 3:169}
assert histogram(ordinary(h) for h in hands if sum(h)%13) == {2:1014}
print("单扣 / 模 6：845 组双候选，169 组三候选。模 13：1014 组双候选。")
buckets = [Counter(coin(h,b) for h in hands) for b in (0,1)]
distribution = Counter(sum(F(1,2*buckets[b][coin(h,b)]) for b in (0,1)) for h in hands)
assert distribution == {F(5,12):1014, F(1,2):1183}
print("共享随机位 / 条件胜率与手牌数：", distribution)

# 双扣同区每坐标值对应四个名额，三扣八个；许可 p 对应 164+2p 及 165+2p。
labels = [tuple(13*i+x for i,x in enumerate(h)) for h in zero]
base = [tuple(4*p+j for p in line for j in range(4))+tuple(range(156,164)) for line in labels]

def extend(initial, permits):
    """在已有匹配上寻找增广路。owner[s] 为匹配到名额 s 的左顶点，-1 表示空。"""
    owner = initial.copy()
    allowed = set(permits)
    def augment(i, visited):
        if i in visited:
            return False
        visited.add(i)
        for p in labels[i]:
            if p in allowed:
                for slot in (164+2*p, 165+2*p):
                    if owner[slot] == -1 or augment(owner[slot], visited):
                        owner[slot] = i
                        return True
        for slot in base[i]:
            if owner[slot] == -1 or augment(owner[slot], visited):
                owner[slot] = i
                return True
        return False
    used = set(owner)
    for i in range(169):
        if i not in used:
            augment(i,set())
    return owner

def check(owner, permits):
    assigned = [(s,i) for s,i in enumerate(owner) if i>=0]
    assert len({i for _,i in assigned}) == len(assigned)
    for s,i in assigned:
        if s < 164:
            assert s in base[i]
        else:
            p = (s-164)//2
            assert p in permits and p in labels[i]
    assert max(Counter(s//2 for s,i in assigned).values()) <= 2
    # 达到手数与可用名额的较小者，故已是最大匹配。
    assert len(assigned) == min(164+2*len(permits),169)
    return len(assigned)

if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("请启用 assert，不要使用 -O")
    init = extend([-1]*(164+2*39), ())
    types = Counter()
    for k in range(4):
        counts = Counter()
        for L in combinations(range(39),k):
            res = extend(init,L)
            counts[check(res,L)] += 1
            if k==3:
                types[len({p%13 for p in L}), len({p//13 for p in L})] += 1
        assert counts == {min(169,164+2*k):comb(39,k)}
        print("k =",k, "匹配手数与清单数",dict(counts))
    assert types == {(1,3):13,(2,2):936,(2,3):468,(3,1):858,(3,2):5148,(3,3):1716}
    print("清单分类（点数种数，花色种数）",dict(sorted(types.items())))
    # 检查得分构造的概率、误判上限与三种条件得分。λ=0 时退化为正文胜率构造。
    for lam in [F(i,10) for i in range(31)]:
        for d in [F(i,100) for i in range(101)]:
            a = min(d,1/(2+lam)) if lam<1 else F(0)
            target = (1+(1-lam)*a)/3
            qA, qB, qC = target+lam*a, target-a, target-a
            assert min(a,qA,qB,qC)>=0 and qA+qB+qC+a==1 and a<=d
            assert qA-lam*a == qB+a == qC+a == target <= F(1,2)
            if lam == 0:
                assert target == min(F(1,2),(1+d)/3)
    print("3,131 组参数的得分构造核对通过。")
