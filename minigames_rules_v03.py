"""Server-authoritative rules for Midnight Sun minigames, isolated from character data."""
import copy
import math
import secrets
import time
from minigames_extra_v06 import GAMES, fresh_extra, play_extra

ROLES = ("mestre", "jogador_1", "jogador_2", "jogador_3")
LABELS = dict(zip(ROLES, ("Mestre / NPC", "Kuro", "Andrias", "Bondobo")))
DEFAULTS = dict(faces=10, limit=10, attempts=3, goal=11, speed=1100)
OPTIONS = dict(faces=(6,8,10,12,20), limit=(5,10,15,20), attempts=(3,5,7),
               goal=(5,7,11), speed=(1800,1100,720))

def fresh(game):
    common = dict(winner=None, log=[])
    if game == "arm":
        return dict(common, pos=0, display=0, rolls=[None,None], round=1)
    if game == "axe":
        return dict(common, shots=[[],[]], turn=0, flight=None)
    if game == "shoe":
        return dict(common, scores=[0,0], shots=[[],[]], turn=0, round=1,
                    flight=None, complete=False, phase=0)
    if game in GAMES:
        return fresh_extra(game)
    raise ValueError("Jogo inválido.")

def setup(game, roles, names, settings):
    if game not in ("arm","axe","shoe")+GAMES or len(roles)!=2 or len(set(roles))!=2 or any(r not in ROLES for r in roles):
        raise ValueError("Escolha dois competidores diferentes.")
    if len(names)!=2 or any(not isinstance(n,str) or not n.strip() or len(n)>32 for n in names):
        raise ValueError("Nomes inválidos.")
    cfg = {k:int(settings.get(k,v)) for k,v in DEFAULTS.items()}
    if any(v not in OPTIONS[k] for k,v in cfg.items()):
        raise ValueError("Configuração inválida.")
    return dict(game=game, roles=list(roles), names=[n.strip() for n in names], settings=cfg,
                board=fresh(game), event=None, locked_until=0, match_id=secrets.token_hex(8))

def wind(s):
    pattern=(.42,-.32,-.48,.28,.35,-.42,.48,-.28)
    return pattern[((s["round"]-1)*2+len(s["shots"][s["turn"]])*2+s["turn"])%len(pattern)]

def landing(p,x,y,w):
    origin=x*.022
    height=1.25+y*.0075
    angle=.70
    g=9.81
    speed=8.48755826*(p/.72)
    vz=speed*math.sin(angle)
    t=(vz+math.sqrt(vz*vz+2*g*height))/g
    distance=speed*math.cos(angle)*t
    direction=math.atan2(-origin*.70,8.5)
    lateral=origin+math.sin(direction)*distance+w*(t/1.44)**2
    depth=math.cos(direction)*distance-8.5
    dist=math.hypot(lateral,depth)
    return dict(lateral=lateral,depth=depth,dist=dist,ringer=dist<=.29,
                origin=origin,height=height,time=t,vz=vz,wind=w)

def shoe_score(shots):
    rings=[sum(bool(x["ringer"]) for x in a) for a in shots]
    if any(rings):
        return [3*max(0,rings[0]-rings[1]),3*max(0,rings[1]-rings[0])]
    ds=[sorted(x["dist"] for x in a) for a in shots]
    if abs(ds[0][0]-ds[1][0])<1e-7:
        return [0,0]
    w=int(ds[1][0]<ds[0][0])
    out=[0,0]
    out[w]=sum(d<ds[1-w][0] for d in ds[w])
    return out

def axe_landing(v):
    r=192+(4-v)*10 if v<=4 else 155-(v-5)*8 if v<=10 else 104-(v-11)*7 if v<=16 else 0 if v==20 else 48-(v-17)*14
    rng=secrets.SystemRandom()
    a=rng.random()*math.tau
    return dict(x=690+r*math.cos(a),y=242+r*math.sin(a),rotation=rng.random()*1.3-.65,
                points=0 if v<=4 else 1 if v<=10 else 2 if v<=16 else 3,value=v)

def active(room):
    s=room["board"]
    return int(s["rolls"][0] is not None) if room["game"]=="arm" else s["turn"]

def apply_action(room, role, action, now=None, randbelow=secrets.randbelow):
    if role not in ROLES or not room or role not in room["roles"] and role!="mestre":
        raise ValueError("Sem permissão para jogar.")
    now=time.time() if now is None else now
    if now < room.get("locked_until",0):
        raise ValueError("Aguarde a animação anterior.")
    r=copy.deepcopy(room)
    g,s,c=r["game"],r["board"],r["settings"]
    if s["winner"] is not None:
        raise ValueError("Partida encerrada.")
    i=active(r)
    kind=action.get("kind")
    if kind=="next" and g=="shoe" and s["complete"]:
        s.update(round=s["round"]+1,shots=[[],[]],turn=0,complete=False,phase=0)
        r.update(event={"kind":"next"},locked_until=now)
        return r
    if role != r["roles"][i]:
        raise ValueError("Não é sua vez.")
    if action.get("player") != i:
        raise ValueError("Turno desatualizado.")
    name=r["names"][i]
    def log(msg):
        s["log"]=[msg]+s["log"][:79]
    def win(w):
        s["winner"]=w
        log("Vitória: "+r["names"][w])
    if g=="arm" and kind=="roll":
        f=c["faces"]; v=1+randbelow(f)
        s["rolls"][i]=v
        log(f"{name} rolou {v}")
        if i==1:
            l=c["limit"]
            s["pos"]=max(-l,min(l,s["pos"]+s["rolls"][1]-s["rolls"][0]))
            log(f'Marcador: {s["pos"]}')
            if abs(s["pos"])==l: win(int(s["pos"]>0))
            else: s.update(round=s["round"]+1,rolls=[None,None])
        r.update(event=dict(kind="arm",player=i,value=v,sides=f),locked_until=now+.9)
    elif g=="axe" and kind=="roll":
        v=1+randbelow(20); shot=axe_landing(v); shot["player"]=i
        s["shots"][i].append(shot)
        log(f'{name} · d20 {v} → {shot["points"]} ponto(s)')
        a,b=map(len,s["shots"])
        if a==b and a>=c["attempts"]:
            totals=[sum(x["points"] for x in t) for t in s["shots"]]
            if totals[0]!=totals[1]: win(int(totals[1]>totals[0]))
        s["turn"]=1-i
        r.update(event=dict(kind="axe",player=i,value=v,sides=20,shot=shot),locked_until=now+1.3)
    elif g=="shoe" and kind=="throw" and not s["complete"]:
        try:
            p,x,y=(float(action[k]) for k in ("power","x","y"))
        except (TypeError,ValueError,KeyError,OverflowError):
            raise ValueError("Mira inválida.")
        if not all(map(math.isfinite,(p,x,y))) or not (0<=p<=1 and -100<=x<=100 and -100<=y<=100):
            raise ValueError("Mira inválida.")
        shot=landing(p,x,y,wind(s)); shot["player"]=i
        s["shots"][i].append(shot)
        log(name+" · "+("RINGER!" if shot["ringer"] else f'{shot["dist"]:.2f} m do pino · '+("curta" if shot["depth"]<-.2 else "longa" if shot["depth"]>.2 else "distância boa")+(" / "+("direita" if shot["lateral"]>0 else "esquerda") if abs(shot["lateral"])>.2 else "")))
        s["turn"]=1-i
        if all(len(a)==2 for a in s["shots"]):
            score=shoe_score(s["shots"])
            s["scores"]=[a+b for a,b in zip(s["scores"],score)]
            log(f'Rodada {s["round"]}: +{score[0]} / +{score[1]}')
            s["complete"]=True
            if max(s["scores"])>=c["goal"] and s["scores"][0]!=s["scores"][1]:
                win(int(s["scores"][1]>s["scores"][0]))
        r.update(event=dict(kind="shoe",player=i,shot=shot,power=p,x=x,y=y),locked_until=now+.75)
    else:
        raise ValueError("Jogada inválida.")
    return r


def open_action(room, action, now=None, randbelow=secrets.randbelow):
    """Open table: anyone can operate the current side; revision CAS is still required."""
    now=time.time() if now is None else now
    if not room or not room.get("match_id"):
        raise ValueError("Sala ainda não inicializada.")
    if now < room.get("locked_until",0):
        raise ValueError("Aguarde a animação anterior.")
    kind=action.get("kind")
    if kind in ("switch","reset"):
        g=action.get("game") if kind=="switch" else room["game"]
        return setup(g,["jogador_1","jogador_2"],room["names"],room["settings"])
    if kind=="rename":
        i=action.get("player")
        name=action.get("name")
        if type(i) is not int or i not in (0,1) or not isinstance(name,str) or len(name)>32:
            raise ValueError("Nome inválido.")
        r=copy.deepcopy(room)
        r["names"][i]=name.strip() or f"Jogador {i+1}"
        r["event"]=None
        return r
    if kind=="setting":
        k=action.get("key"); v=action.get("value")
        allowed={"arm":("faces","limit"),"axe":("attempts",),"shoe":("goal","speed")}
        if not isinstance(k,str) or k not in allowed.get(room["game"],()) or type(v) is not int or v not in OPTIONS[k]:
            raise ValueError("Configuração inválida.")
        s=room["board"]; g=room["game"]
        started=(s["round"]>1 or any(x is not None for x in s["rolls"])) if g=="arm" else (any(s["shots"]) or (g=="shoe" and s["round"]>1))
        if started:
            raise ValueError("Reinicie a partida para alterar as regras.")
        r=copy.deepcopy(room); r["settings"][k]=v; r["event"]=None
        return r
    if room["game"] in GAMES:
        return play_extra(room,action,now,randbelow)
    return apply_action(room,room["roles"][active(room)],action,now=now,randbelow=randbelow)
