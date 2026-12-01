"""Five extra open-table minigames. No character or combat data is touched."""
import copy
import math
from collections import Counter

GAMES=("bow","forge","poker","drink","strength")
LIMITS={"bow":5,"forge":5,"strength":3}
HAND_NAMES=("Carta alta","Par","Dois pares","Trinca","Sequência","Full house","Quadra","Cinco iguais")

def fresh_extra(g):
    return dict(turn=0,round=1,winner=None,log=[],scores=[0,0],shots=[[],[]],
                hands=[[],[]],stage="first",wins=[0,0],fails=[0,0])

def rank_hand(hand):
    count=Counter(hand)
    ordered=sorted(((n,v) for v,n in count.items()),reverse=True)
    ns=sorted(count.values(),reverse=True)
    straight=sorted(count) in ([1,2,3,4,5],[2,3,4,5,6])
    cat=7 if ns==[5] else 6 if ns==[4,1] else 5 if ns==[3,2] else 4 if straight else 3 if ns==[3,1,1] else 2 if ns==[2,2,1] else 1 if ns==[2,1,1,1] else 0
    return (cat,*([max(hand)] if straight else [v for n,v in ordered]))

def unit(a,k,lo=0,hi=1):
    try: v=float(a[k])
    except (ValueError,TypeError,KeyError,OverflowError): raise ValueError("Entrada inválida.")
    if not math.isfinite(v) or not lo<=v<=hi: raise ValueError("Entrada inválida.")
    return v

def aim_target(n,i,phase):
    wind=(-.09,.07,.12,-.08,.04)[n%5]*(1 if i==0 else -1)
    return (.5+.13*math.sin(phase*math.tau)+wind,.5+.09*math.cos(phase*math.tau))

def skill_score(g,a,n,i):
    if g=="bow":
        x,y,p=unit(a,"x"),unit(a,"y"),unit(a,"phase")
        tx,ty=aim_target(n,i,p)
        d=math.hypot(x-tx,y-ty)
        pts=max(0,10-math.floor(d/.036)) if d<=.36 else 0
        return pts,dict(x=x,y=y,tx=tx,ty=ty,dist=d)
    if g=="forge":
        p,x=unit(a,"power"),unit(a,"x")
        target=(.25,.4,.58,.72,.5)[n%5]
        ideal=(.62,.56,.67,.60,.53)[n%5]
        pts=max(0,round(100*(1-1.7*abs(p-ideal)-1.9*abs(x-target))))
        return pts,dict(power=p,x=x,target=target)
    p,q=unit(a,"power"),unit(a,"precision")
    pts=round(100*p*max(0,1-2*abs(q-.5)))
    return pts,dict(power=p,precision=q)

def play_extra(room,action,now,randbelow):
    r=copy.deepcopy(room);g=r["game"];s=r["board"];i=s["turn"];n=len(s["shots"][i]);kind=action.get("kind")
    if s["winner"] is not None: raise ValueError("Partida encerrada.")
    if action.get("player")!=i: raise ValueError("Turno desatualizado.")
    name=r["names"][i]
    def log(m): s["log"]=[m]+s["log"][:79]
    def win(w): s["winner"]=w;log("Vitória: "+r["names"][w])
    def event(k,**kw): r.update(event=dict(kind=k,player=i,**kw),locked_until=now+(.9 if k in ("poker","drink") else .5))
    if g in LIMITS and kind=="skill":
        pts,data=skill_score(g,action,n,i)
        shot=dict(data,points=pts,player=i);s["shots"][i].append(shot)
        s["scores"][i]=max(s["scores"][i],pts) if g=="strength" else s["scores"][i]+pts
        log(f"{name} · {pts} pontos")
        s["turn"]=1-i
        if len(s["shots"][0])==len(s["shots"][1]) and len(s["shots"][0])>=LIMITS[g]:
            if s["scores"][0]!=s["scores"][1]:win(int(s["scores"][1]>s["scores"][0]))
            elif g=="strength":
                # Sudden death compares only the additional pair, not tied records.
                a,b=[t[-1]["points"] for t in s["shots"]]
                if a!=b:win(int(b>a))
        event(g,shot=shot)
    elif g=="drink" and kind=="roll":
        dc=min(19,7+2*(s["round"]-1));v=1+randbelow(20)
        fail=v<dc;s["fails"][i]+=int(fail);s["scores"][i]+=int(not fail)
        s["shots"][i].append(dict(value=v,dc=dc,fail=fail))
        log(f"{name} · d20 {v} / CD {dc} · "+("falhou" if fail else "resistiu"))
        s["turn"]=1-i
        if i==1:
            a,b=s["fails"]
            if max(a,b)>=2 and a!=b:win(int(b<a))
            else:s["round"]+=1
        event(g,value=v,sides=20,fail=fail)
    elif g=="poker" and kind in ("roll","reroll"):
        if s["stage"]=="first" and kind=="roll":
            hand=[1+randbelow(6) for _ in range(5)];s["hands"][i]=hand;s["stage"]="second"
            log(name+" · "+HAND_NAMES[rank_hand(hand)[0]]);event(g,values=hand,sides=6)
        elif s["stage"]=="second" and kind=="reroll":
            indices=action.get("indices")
            if not isinstance(indices,list) or any(type(x) is not int or not 0<=x<5 for x in indices) or len(set(indices))!=len(indices):
                raise ValueError("Seleção inválida.")
            hand=s["hands"][i]
            vals=[1+randbelow(6) for _ in indices]
            for j,v in zip(indices,vals):hand[j]=v
            log(name+" · "+HAND_NAMES[rank_hand(hand)[0]])
            s["shots"][i].append(dict(hand=hand[:]))
            event(g,values=vals,sides=6)
            if i==0:s.update(turn=1,stage="first")
            else:
                a,b=map(rank_hand,s["hands"])
                if a!=b:
                    w=int(b>a);s["scores"][w]+=1;log("Mão: "+r["names"][w])
                    if s["scores"][w]>=2:win(w)
                else:log("Mão empatada.")
                s["stage"]="done"
        else:raise ValueError("Etapa inválida.")
    elif g=="poker" and kind=="next" and s["stage"]=="done":
        s.update(turn=0,stage="first",hands=[[],[]],round=s["round"]+1)
        r.update(event=None,locked_until=now)
    else:raise ValueError("Jogada inválida.")
    return r
