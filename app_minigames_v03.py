"""Independent minigames app: open synchronized table, no identity selector."""
import time
import threading
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from shared_backend import config_value
from minigames_rules_v03 import setup, open_action

ROOT = Path(__file__).resolve().parent
TABLE = "minigames_v03_room"
COMPONENT = components.declare_component("midnight_minigames_v03", path=str(ROOT/"minigames_component_v03"))

@st.cache_resource(show_spinner=False)
def _server_client(url, key):
    from supabase import create_client
    return create_client(str(url),str(key))

def client():
    url=config_value("SUPABASE_URL")
    key=config_value("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not key:
        raise RuntimeError("Configure o acesso privado do servidor.")
    return _server_client(url,key)

def read_room(db):
    rows=db.table(TABLE).select("revision,state").eq("id","main").limit(1).execute().data
    if len(rows or [])!=1:
        raise RuntimeError("Sala não inicializada.")
    return rows[0]

def cas(db, revision, room):
    result=(db.table(TABLE).update({"revision":revision+1,"state":room})
            .eq("id","main").eq("revision",revision).execute())
    return bool(result.data)

@st.cache_resource(show_spinner=False)
def room_cache():
    return {"guard": threading.RLock(), "row": None, "at": 0.0}

def cached_room(db, force=False):
    cache=room_cache()
    with cache["guard"]:
        if force or cache["row"] is None or time.monotonic()-cache["at"]>=.25:
            row=read_room(db)
            if not row["state"].get("match_id"):
                initial=setup("arm",["jogador_1","jogador_2"],["Jogador 1","Jogador 2"],{})
                cas(db,row["revision"],initial)
                row=read_room(db)
            cache.update(row=row,at=time.monotonic())
        return cache["row"]

def commit_action(db,row,value):
    cache=room_cache()
    with cache["guard"]:
        if type(value.get("revision")) is not int or value["revision"]!=row["revision"]:
            raise ValueError("A partida mudou. Aguarde e tente novamente.")
        new=open_action(row["state"],value)
        if not cas(db,row["revision"],new):
            cache.update(row=None,at=0.0)
            raise ValueError("Outra jogada foi registrada primeiro. Atualize o turno.")
        updated={"revision":row["revision"]+1,"state":new}
        cache.update(row=updated,at=time.monotonic())
        return updated

def online(db):
    widget_key="mini_online_fast_v05"
    @st.fragment(run_every=.35)
    def live_room():
        connection_error=""
        try:
            row=cached_room(db)
            st.session_state["_mini_last_room"]=row
        except Exception:
            row=st.session_state.get("_mini_last_room",{"revision":-1,"state":{}})
            connection_error="Conexão indisponível. Reconectando…"

        def consume(value):
            nonlocal row
            if not isinstance(value,dict):
                return False
            request_id=value.get("id")
            if not isinstance(request_id,str) or not 1<=len(request_id)<=100 or request_id==st.session_state.get("_mini_ack"):
                return False
            st.session_state["_mini_ack"]=request_id
            st.session_state["_mini_error"]=""
            try:
                if connection_error:
                    raise ValueError("Sem conexão. Nenhuma jogada foi registrada.")
                row=commit_action(db,row,value)
                st.session_state["_mini_last_room"]=row
            except ValueError as exc:
                st.session_state["_mini_error"]=str(exc)
            except Exception:
                st.session_state["_mini_error"]="Falha na comunicação. Confira o estado antes de tentar novamente."
            return True

        # Keyed component state is available before rendering on widget-triggered reruns.
        consume(st.session_state.get(widget_key))
        state=row["state"]
        value=COMPONENT(mode="online",role="open",room=state,revision=row["revision"],
                        lock_ms=max(0,int((state.get("locked_until",0)-time.time())*1000)),
                        ack=st.session_state.get("_mini_ack"),error=st.session_state.get("_mini_error",""),
                        connection_error=connection_error,key=widget_key,default=None)
        # Compatibility path for component versions that deliver value only at the call.
        if consume(value):
            try:
                st.rerun(scope="fragment")
            except st.errors.StreamlitAPIException:
                st.rerun()
    live_room()

def main():
    st.set_page_config(page_title="Midnight Sun — Salão dos Desafios",layout="wide",page_icon="🌘")
    st.markdown("<style>[data-testid='stAppViewBlockContainer']{max-width:1500px;padding-top:1rem;padding-bottom:0}</style>",unsafe_allow_html=True)
    ready=bool(config_value("SUPABASE_URL") and config_value("SUPABASE_SERVICE_ROLE_KEY"))
    mode="Multiplayer" if ready else "Local"
    if mode=="Local":
        if not ready:
            st.caption("Para habilitar multiplayer, configure SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY nos Secrets.")
        COMPONENT(mode="local",key="mini_local_fast_v05",default=None)
        return
    if not ready:
        st.warning("Multiplayer exige SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY. O modo local continua disponível.")
        return
    try:
        db=client()
    except Exception:
        st.error("Não foi possível conectar ao Supabase. Confira os Secrets do aplicativo.")
        return
    online(db)

if __name__=="__main__":
    main()
