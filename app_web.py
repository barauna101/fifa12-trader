from datetime import datetime, timedelta
import json
from pathlib import Path
import streamlit as st

# Configuração da página para mobile/desktop
st.set_page_config(
    page_title="FIFA12 Trader — Pro Master", page_icon="⚡", layout="wide"
)

# Estilização CSS personalizada (Dark Mode High-Tech)
st.markdown(
    """
    <style>
    .stApp { background-color: #080B10; color: #F8FAFC; }
    div[data-testid="stMetricValue"] { font-family: 'Consolas', monospace; }
    .stButton>button { width: 100%; border-radius: 8px; font-weight: bold; }
    </style>
""",
    unsafe_allow_html=True,
)

ARQUIVO = Path("fifa12_trader_data.json")


# Persistência de Dados
def carregar_dados():
    if ARQUIVO.exists():
        with open(ARQUIVO, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "banca_ativa": "Banca Principal",
        "bancas": {
            "Banca Principal": {
                "banca_inicial": 100.0,
                "apostas": [],
                "stop_win": 50.0,
                "stop_loss": 30.0,
            }
        },
    }


def salvar_dados(dados):
    with open(ARQUIVO, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=4)


# Inicializa estado da sessão
if "data" not in st.session_state:
    st.session_state.data = carregar_dados()

dados = st.session_state.data
bancas = dados["bancas"]
banca_ativa = dados.get("banca_ativa", list(bancas.keys())[0])

if banca_ativa not in bancas:
    banca_ativa = list(bancas.keys())[0]

dados_banca = bancas[banca_ativa]

# --- SIDEBAR (CONFIGURAÇÕES E BANCAS) ---
st.sidebar.title("⚡ FIFA12 PRO MASTER")

# Seleção de Banca
banca_selecionada = st.sidebar.selectbox(
    "PERFIL DE OPERAÇÃO", list(bancas.keys()), index=list(bancas.keys()).index(banca_ativa)
)

if banca_selecionada != banca_ativa:
    dados["banca_ativa"] = banca_selecionada
    salvar_dados(dados)
    st.rerun()

# Criar Nova Banca
with st.sidebar.expander("➕ Nova Banca"):
    novo_nome = st.text_input("Nome da Banca")
    val_init = st.number_input("Valor Inicial (R$)", min_value=0.0, value=100.0)
    if st.button("Criar"):
        if novo_nome and novo_nome not in bancas:
            bancas[novo_nome] = {
                "banca_inicial": val_init,
                "apostas": [],
                "stop_win": 0.0,
                "stop_loss": 0.0,
            }
            dados["banca_ativa"] = novo_nome
            salvar_dados(dados)
            st.rerun()

st.sidebar.markdown("---")
st.sidebar.subheader("🔒 Banca Base Inicial")
st.sidebar.info(f"R$ {dados_banca['banca_inicial']:.2f}")

# Metas
st.sidebar.subheader("🎯 Gerenciamento de Risco")
stop_w = st.sidebar.number_input(
    "Stop Win (R$)", value=float(dados_banca.get("stop_win", 0.0))
)
stop_l = st.sidebar.number_input(
    "Stop Loss (R$)", value=float(dados_banca.get("stop_loss", 0.0))
)

if stop_w != dados_banca.get("stop_win") or stop_l != dados_banca.get("stop_loss"):
    dados_banca["stop_win"] = stop_w
    dados_banca["stop_loss"] = stop_l
    salvar_dados(dados)

# --- DASHBOARD PRINCIPAL ---
apostas = dados_banca["apostas"]
lucro_total = sum(a["lucro"] for a in apostas)
banca_atual = dados_banca["banca_inicial"] + lucro_total

# Cards Superiores
c1, c2, c3, c4 = st.columns(4)
c1.metric("SALDO ATUAL", f"R$ {banca_atual:.2f}")

lucro_hoje = sum(
    a["lucro"]
    for a in apostas
    if a["data"].startswith(datetime.now().strftime("%d/%m/%Y"))
)
c2.metric("LUCRO HOJE", f"R$ {lucro_hoje:+.2f}")

encerradas = [a for a in apostas if a["resultado"] in ["GREEN", "RED"]]
win_rate = (
    (sum(1 for a in encerradas if a["resultado"] == "GREEN") / len(encerradas) * 100)
    if encerradas
    else 0.0
)
c3.metric("WIN RATE", f"{win_rate:.1f}%")

total_apostado = sum(a["valor"] for a in encerradas)
roi = (lucro_total / total_apostado * 100) if total_apostado else 0.0
c4.metric("ROI TOTAL", f"{roi:+.1f}%")

# Alertas de Meta
if stop_w > 0 and lucro_hoje >= stop_w:
    st.success("🎯 META DE STOP WIN ATINGIDA HOJE!")
elif stop_l > 0 and lucro_hoje <= -abs(stop_l):
    st.error("🛑 STOP LOSS ATINGIDO HOJE!")

st.markdown("---")

# --- REGISTRO DE NOVA ENTRADA ---
col_form, col_hist = st.columns([1, 2])

with col_form:
    st.subheader("➕ Nova Entrada")
    selecao = st.text_input("Seleção / Mercado", value="FIFA / Geral")
    odd = st.number_input("ODD", min_value=1.01, value=1.80, step=0.05)
    valor = st.number_input("Stake (R$)", min_value=1.0, value=10.0, step=5.0)

    lucro_est = valor * (odd - 1)
    st.caption(f"Lucro Potencial: **+R$ {lucro_est:.2f}**")

    if st.button("REGISTRAR ENTRADA", type="primary"):
        nova = {
            "id": len(apostas) + 1,
            "data": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "selecao": selecao,
            "odd": odd,
            "valor": valor,
            "resultado": "PENDENTE",
            "lucro": 0.0,
        }
        apostas.append(nova)
        salvar_dados(dados)
        st.rerun()

# --- HISTÓRICO E RESOLUÇÃO ---
with col_hist:
    st.subheader("📋 Histórico de Operações")

    if not apostas:
        st.info("Nenhuma aposta registrada ainda.")
    else:
        for idx, a in enumerate(reversed(apostas)):
            real_idx = len(apostas) - 1 - idx
            with st.container():
                cols = st.columns([2, 1, 1, 2, 2])
                cols[0].write(f"**{a['selecao']}**\n\n_{a['data']}_")
                cols[1].write(f"Odd: **{a['odd']:.2f}**")
                cols[2].write(f"R$ **{a['valor']:.2f}**")

                # Status e Botões
                if a["resultado"] == "PENDENTE":
                    if cols[3].button("🟢 GREEN", key=f"g_{real_idx}"):
                        a["resultado"] = "GREEN"
                        a["lucro"] = a["valor"] * (a["odd"] - 1)
                        salvar_dados(dados)
                        st.rerun()
                    if cols[4].button("🔴 RED", key=f"r_{real_idx}"):
                        a["resultado"] = "RED"
                        a["lucro"] = -a["valor"]
                        salvar_dados(dados)
                        st.rerun()
                else:
                    cor = "green" if a["resultado"] == "GREEN" else "red"
                    cols[3].markdown(f"**:{cor}[{a['resultado']}]**")
                    cols[4].write(f"**R$ {a['lucro']:+.2f}**")

            st.divider()