"""Independent minigames app: open synchronized table, no identity selector."""
import time
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from shared_backend import config_value
from minigames_rules_v03 import setup, open_action

ROOT = Path(__file__).resolve().parent
TABLE = "minigames_v03_room"
COMPONENT = components.declare_component("midnight_minigames_v03", path=str(ROOT/"minigames_component_v03"))

@st.cache_data(show_spinner=False)
def original_roller():
    try:
        import dice3d
        return dict(html=dice3d.HTML, js=dice3d.JS, three=dice3d.THREE_URL,
                    audio=dice3d.DICE_AUDIO, palette=dice3d.PALETTE)
    except (ImportError,OSError):
        return None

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

def online(db):
    @st.fragment(run_every=1.0)
    def live_room():
        ack=st.session_state.get("_mini_ack")
        error=st.session_state.get("_mini_error","")
        connection_error=""
        try:
            row=read_room(db)
            if not row["state"].get("match_id"):
                initial=setup("arm",["jogador_1","jogador_2"],["Jogador 1","Jogador 2"],{})
                cas(db,row["revision"],initial)
                row=read_room(db)
            st.session_state["_mini_last_room"]=row
        except Exception:
            row=st.session_state.get("_mini_last_room",{"revision":-1,"state":{}})
            connection_error="Conexão indisponível. Reconectando…"
        state=row["state"]
        value=COMPONENT(mode="online",role="open",room=state,revision=row["revision"],
                        lock_ms=max(0,int((state.get("locked_until",0)-time.time())*1000)),
                        original=original_roller(),ack=ack,error=error,
                        connection_error=connection_error,key="mini_online_open_v04",default=None)
        if not isinstance(value,dict):
            return
        request_id=value.get("id")
        if not isinstance(request_id,str) or not 1<=len(request_id)<=100 or request_id==ack:
            return
        st.session_state["_mini_ack"]=request_id
        st.session_state["_mini_error"]=""
        try:
            if connection_error:
                raise ValueError("Sem conexão. Nenhuma jogada foi registrada.")
            if type(value.get("revision")) is not int or value["revision"]!=row["revision"]:
                raise ValueError("A partida mudou. Aguarde e tente novamente.")
            new=open_action(state,value)
            if not cas(db,row["revision"],new):
                raise ValueError("Outra jogada foi registrada primeiro. Atualize o turno.")
        except ValueError as exc:
            st.session_state["_mini_error"]=str(exc)
        except Exception:
            st.session_state["_mini_error"]="Falha na comunicação. Confira o estado antes de tentar novamente."
        # Next automatic fragment tick sends the acknowledgement and new room.
    live_room()

def main():
    st.set_page_config(page_title="Midnight Sun — Salão dos Desafios",layout="wide",page_icon="🌘")
    st.markdown("<style>[data-testid='stAppViewBlockContainer']{max-width:1500px;padding-top:1rem;padding-bottom:0}</style>",unsafe_allow_html=True)
    ready=bool(config_value("SUPABASE_URL") and config_value("SUPABASE_SERVICE_ROLE_KEY"))
    mode="Multiplayer" if ready else "Local"
    if mode=="Local":
        if not ready:
            st.caption("Para habilitar multiplayer, configure SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY nos Secrets.")
        COMPONENT(mode="local",original=original_roller(),key="mini_local_v03",default=None)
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
