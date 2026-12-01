# Midnight Sun — Salão dos Desafios V03

O app publicado em `app_minigames_v02.py` passa a encaminhar para V03. O ponto de entrada novo é `app_minigames_v03.py`; os arquivos do RPG principal não foram modificados.

## Multiplayer
No Streamlit Community Cloud, abra **Manage app → Settings → Secrets** do aplicativo de minigames. Copie do aplicativo/painel autenticado existente as configurações abaixo, mantendo seus valores reais e os hashes privados (não compartilhe em chat ou GitHub).
```toml
SUPABASE_URL = "https://SEU_PROJETO.supabase.co"
SUPABASE_SERVICE_ROLE_KEY = "CHAVE_PRIVADA_EXISTENTE"
[ACCESS_PASSWORD_HASHES]
mestre = "HASH_EXISTENTE"
jogador_1 = "HASH_EXISTENTE"
jogador_2 = "HASH_EXISTENTE"
jogador_3 = "HASH_EXISTENTE"
```
Não use a chave anon no lugar da chave service_role. Não é necessário alterar o painel nem copiar secrets sem relação com minigames. Se o painel ainda não utiliza hashes, configure quatro hashes PBKDF2 com auth_unified.hash_password localmente (senhas de pelo menos 12 caracteres).
Depois de salvar, abra o app em quatro navegadores/perfis, selecione Multiplayer e entre com a senha de cada papel. Mestre escolhe jogo e dois competidores; os demais observam. Para ouvir sons, clique na interface ao menos uma vez em cada navegador.

## Arquitetura
- Uma sala persistente no Supabase, `minigames_v03_room`, com RLS e acesso exclusivamente service_role (chave apenas no servidor Python).
- A interface recebe a sala por consulta periódica (1 s), não por WebSocket. Cada mutação usa compare-and-swap pela revisão e regras de autorização no servidor.
- Dados lançados no servidor, trajetória e pontuação também calculadas no servidor. A ferradura captura a mira/força no cliente para não penalizar a latência; esses valores não são prova criptográfica de timing e um usuário com devtools pode forjá-los.
- Clientes conectados reproduzem os mesmos eventos; reconexão mostra o estado atual sem reexecutar a partida. Atrasos grandes podem pular animações antigas.
- Modo local permanece sem login e sem banco; sem Secrets o modo multiplayer é desabilitado.

## Teste de aceitação
1. Abra quatro sessões independentes e autentique mestre, Kuro, Andrias, Bondobo.
2. Inicie machados Kuro vs Andrias: somente Kuro pode apertar azul; só Andrias pode apertar vermelho no turno seguinte. Mestre e Bondobo assistem.
3. Confirme resultados e placar idênticos nos quatro navegadores; tente clique duplo e recarregue uma sessão.
4. Repita com queda de braço e ferraduras. A barra de força se move apenas na sessão ativa, o lançamento e placar são compartilhados.
5. Teste modo Local e confirme que não altera a sala compartilhada.
