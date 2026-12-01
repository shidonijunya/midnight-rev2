# Midnight Sun — Minigames V04

Mesmo endereço Streamlit e mesmos Secrets da V03: SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY, somente no servidor. Não exige hashes, login ou seleção de identidade.

A sala abre automaticamente. Qualquer participante pode editar os dois nomes na configuração lateral, escolher o jogo, reiniciar ou executar a jogada do turno ativo. Todos visualizam o mesmo estado por consultas a cada segundo. Trocar de jogo inicia uma nova partida, preservando nomes e configurações. Mudanças de nome são enviadas ao sair do campo ou apertar Enter. Ajustes de regras são permitidos antes da primeira jogada.

O acesso é intencionalmente aberto: qualquer visitante pode jogar ou reiniciar. A revisão CAS, validação de turno, RLS e chave exclusivamente no servidor permanecem. O banco de fichas não é alterado. Sem Secrets o aplicativo inicia em modo local.

Teste em quatro navegadores: confirme nomes, jogo, placar, alternância, reconexão e reset compartilhados. A barra da ferradura continua local; o lançamento é compartilhado.
