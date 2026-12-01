"""Independent V03 app; local mode and password-authenticated shared table."""
import time
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components
from auth_unified import credentials_ready, login_gate, logout
from shared_backend import config_value
from minigames_rules_v03 import LABELS, DEFAULTS, OPTIONS, setup, apply_action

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

def master_setup(db):
    with st.expander("Mestre · escolher jogo, competidores e iniciar partida"):
        games={"arm":"Queda de braço","axe":"Machados","shoe":"Ferraduras"}
        with st.form("minigame_setup"):
            g=st.selectbox("Minigame",list(games),format_func=games.get)
            a,b=st.columns(2)
            with a:
                p0=st.selectbox("Azul · acesso",list(LABELS),index=1,format_func=LABELS.get)
                n0=st.text_input("Nome azul (opcional)",max_chars=32)
            with b:
                p1=st.selectbox("Vermelho · acesso",list(LABELS),index=0,format_func=LABELS.get)
                n1=st.text_input("Nome vermelho (opcional)",max_chars=32)
            c=st.columns(5)
            labels={"faces":"Dado","limit":"Limite","attempts":"Machados","goal":"Ferraduras","speed":"Barra (ms)"}
            cfg={}
            for col,(k,v) in zip(c,OPTIONS.items()):
                with col:
                    cfg[k]=st.selectbox(labels[k],v,index=v.index(DEFAULTS[k]),
                                         format_func=(lambda n:f"1d{n}") if k=="faces" else str)
            confirmed=st.checkbox("Confirmo iniciar uma nova partida, substituindo a anterior.")
            submitted=st.form_submit_button("Iniciar / reiniciar partida",use_container_width=True)
        if submitted:
            if not confirmed:
                st.warning("Marque a confirmação para substituir a partida.")
                return
            try:
                new=setup(g,[p0,p1],[n0 or LABELS[p0],n1 or LABELS[p1]],cfg)
                old=read_room(db)
                if time.time()<old["state"].get("locked_until",0):
                    st.warning("Aguarde a animação atual antes de reiniciar.")
                elif cas(db,old["revision"],new):
                    st.success("Partida iniciada para todos.")
                else:
                    st.warning("A sala mudou. Tente novamente.")
            except ValueError as exc:
                st.warning(str(exc))
            except Exception:
                st.error("Não foi possível iniciar a partida. Verifique a conexão.")

def online(role, db):
    @st.fragment(run_every=1.0)
    def live_room():
        ack=st.session_state.get("_mini_ack")
        error=st.session_state.get("_mini_error","")
        connection_error=""
        try:
            row=read_room(db)
            st.session_state["_mini_last_room"]=row
        except Exception:
            row=st.session_state.get("_mini_last_room",{"revision":-1,"state":{}})
            connection_error="Conexão indisponível. Reconectando…"
        state=row["state"]
        value=COMPONENT(mode="online",role=role,room=state,revision=row["revision"],
                        lock_ms=max(0,int((state.get("locked_until",0)-time.time())*1000)),
                        original=original_roller(),ack=ack,error=error,
                        connection_error=connection_error,key="mini_online_v03",default=None)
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
            new=apply_action(state,role,value)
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
    ready=credentials_ready() and bool(config_value("SUPABASE_URL") and config_value("SUPABASE_SERVICE_ROLE_KEY"))
    mode=st.radio("Modo de jogo",["Multiplayer","Local"],index=0 if ready else 1,horizontal=True,key="minigame_mode_v03")
    if mode=="Local":
        if not ready:
            st.caption("Para habilitar multiplayer, copie os Secrets de acesso do painel (URL, chave privada do servidor e quatro hashes).")
        COMPONENT(mode="local",original=original_roller(),key="mini_local_v03",default=None)
        return
    if not ready:
        st.warning("Multiplayer exige SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY e ACCESS_PASSWORD_HASHES com as quatro senhas. O modo local continua disponível.")
        return
    role=login_gate()
    left,right=st.columns([5,1])
    left.caption("Acesso: "+LABELS[role]+" · sala compartilhada · atualização a cada segundo")
    if right.button("Sair",key="mini_logout"):
        logout()
    try:
        db=client()
    except Exception:
        st.error("Não foi possível conectar ao Supabase. Confira os Secrets do aplicativo.")
        return
    if role=="mestre":
        master_setup(db)
    online(role,db)

if __name__=="__main__":
    main()
