import io
import tempfile
import contextlib
from typing import Any

import streamlit as st
from streamlit.components.v1 import html
from pyvis.network import Network

from interpreter import Interpreter   # seu arquivo com a classe Interpreter
from optimizer import (
    optimize,
    build_basic_blocks,
    build_cfg,
    BasicBlock,
)


st.set_page_config(page_title="Interpretador Bytecode + Otimizador",
                   layout="wide")


# --------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------

def load_interpreter_from_uploaded(uploaded_file) -> Interpreter:
    """Cria um Interpreter e carrega o programa a partir do arquivo enviado."""
    content = uploaded_file.getvalue().decode("utf-8")

    # Escreve em arquivo temporário só para reutilizar load_program existente
    with tempfile.NamedTemporaryFile(
        delete=False, mode="w", encoding="utf-8", suffix=".txt"
    ) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    interp = Interpreter()
    interp.load_program(tmp_path)
    return interp


def run_program(interp: Interpreter) -> str:
    """Executa o programa inteiro capturando stdout."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        interp.run()
    return buf.getvalue()


def step_once(interp: Interpreter) -> str:
    """Executa UMA instrução (um passo) capturando stdout."""
    # passo igual ao corpo do while em run()
    idx = int(interp.sp / 4)
    if idx >= len(interp.program):
        return "[Fim do programa]\n"

    instr = interp.program[idx]
    opcode = instr[0]
    args = instr[1] if len(instr) > 1 else "not used"

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            interp.execute(opcode, args)
        except Exception as e:
            print(f"# exception during step: {e}")

    return buf.getvalue()


def show_cfg(interp: Interpreter, title: str = "CFG atual") -> None:
    """Constrói blocos básicos, CFG e mostra usando PyVis."""
    blocks = build_basic_blocks(interp.program, interp.labels)
    build_cfg(blocks, interp.program, interp.labels)

    net = Network(
        height="600px",
        width="100%",
        directed=True,
        notebook=False,
    )

    # adiciona nós (blocos)
    for b in blocks:
        # texto curto no node (primeiras linhas do bloco)
        preview_lines = []
        for instr in b.instructions[:4]:
            preview_lines.append(" ".join(instr))
        node_label = f"B{b.id} [{b.start}-{b.end}]\n" + "\n".join(preview_lines)

        # tooltip com bloco completo
        tooltip = "<br>".join(" ".join(instr) for instr in b.instructions)

        net.add_node(
            b.id,
            label=node_label,
            title=tooltip,
            shape="box"
        )

    # adiciona arestas
    for b in blocks:
        for succ in b.successors:
            net.add_edge(b.id, succ)

    # algumas opções de visual (aumenta distância entre nós via barnesHut / springLength)
    net.set_options("""
        var options = {
          "nodes": {
            "borderWidth": 1,
            "shape": "box",
            "font": {"face": "monospace", "size": 14}
          },
          "edges": {
            "arrows": {"to": {"enabled": true}},
            "smooth": false
          },
          "physics": {
            "enabled": true,
            "stabilization": {"iterations": 200},
            "solver": "barnesHut",
            "barnesHut": {
              "gravitationalConstant": -8000,
              "centralGravity": 0.3,
              "springLength": 300,
              "springConstant": 0.04,
              "damping": 0.09,
              "avoidOverlap": 1
            }
          }
        }
    """)

    net.save_graph("cfg.html")
    with open("cfg.html", "r", encoding="utf-8") as f:
        html(f.read(), height=600)


# --------------------------------------------------------------------
# Estado da sessão
# --------------------------------------------------------------------

if "interpreter" not in st.session_state:
    st.session_state.interpreter = None

if "output" not in st.session_state:
    st.session_state.output = ""

if "step_output" not in st.session_state:
    st.session_state.step_output = ""


# --------------------------------------------------------------------
# Layout
# --------------------------------------------------------------------

st.title("Interpretador Bytecode + Otimizador")

uploaded_file = st.sidebar.file_uploader(
    "Carregar arquivo de bytecode (.txt)",
)

if uploaded_file is not None and st.session_state.interpreter is None:
    st.session_state.interpreter = load_interpreter_from_uploaded(uploaded_file)
    st.session_state.output = ""
    st.session_state.step_output = ""

if uploaded_file is not None:
    st.sidebar.success(f"Arquivo carregado: {uploaded_file.name}")
else:
    st.sidebar.info("Carregue um arquivo de bytecode para começar.")


tab_exec, tab_opt = st.tabs(["Execução", "Otimização / CFG"])


# --------------------------------------------------------------------
# Aba Execução
# --------------------------------------------------------------------

with tab_exec:
    st.subheader("Execução do Programa")

    col_btns, col_state = st.columns([1, 1])

    with col_btns:
        if st.button("Resetar interpretador", type="secondary", use_container_width=True):
            if uploaded_file is not None:
                st.session_state.interpreter = load_interpreter_from_uploaded(uploaded_file)
                st.session_state.output = ""
                st.session_state.step_output = ""

        if st.button("Rodar programa inteiro", type="primary", use_container_width=True):
            if st.session_state.interpreter is not None:
                out = run_program(st.session_state.interpreter)
                st.session_state.output = out

        if st.button("Executar 1 passo", use_container_width=True):
            if st.session_state.interpreter is not None:
                out = step_once(st.session_state.interpreter)
                st.session_state.step_output += out

    with col_state:
        st.markdown("### Estado atual")
        interp = st.session_state.interpreter
        if interp is not None:
            st.write(f"**SP (bytes):** {interp.sp}")
            st.write(f"**Instrução atual (idx):** {int(interp.sp / 4)} / {len(interp.program)-1}")
            st.write("**Stack:**", interp.stack)
            st.write("**Memória:**", interp.memory)
        else:
            st.info("Nenhum interpretador carregado ainda.")

    st.markdown("### Saída do programa (run)")
    st.text_area(
        "stdout (run)",
        st.session_state.output,
        height=200,
        label_visibility="collapsed"
    )

    st.markdown("### Saída dos passos (step-by-step)")
    st.text_area(
        "stdout (steps)",
        st.session_state.step_output,
        height=200,
        label_visibility="collapsed"
    )


# --------------------------------------------------------------------
# Aba Otimização / CFG
# --------------------------------------------------------------------

with tab_opt:
    st.subheader("Otimização e Visualização do CFG")

    if st.session_state.interpreter is None:
        st.info("Carregue um programa na aba de Execução primeiro.")
    else:
        interp = st.session_state.interpreter

        col_left, col_right = st.columns([1, 2])

        with col_left:
            st.markdown("### Ações")

            if st.button("Mostrar CFG atual (sem otimizar)", use_container_width=True):
                st.session_state.show_cfg_before = True
                st.session_state.show_cfg_after = False

            if st.button("Aplicar optimize() no programa", type="primary", use_container_width=True):
                optimize(interp)
                st.session_state.show_cfg_after = True
                st.session_state.show_cfg_before = False
                st.success("Programa otimizado! Veja o CFG atualizado ao lado.")

            st.markdown("### Trecho do programa atual")
            prog_lines = [
                f"{i:03d}: " + " ".join(instr)
                for i, instr in enumerate(interp.program)
            ]
            st.text_area(
                "Programa (bytecode otimizado / atual)",
                "\n".join(prog_lines),
                height=300,
                label_visibility="collapsed",
            )

        with col_right:
            if "show_cfg_before" not in st.session_state:
                st.session_state.show_cfg_before = False
            if "show_cfg_after" not in st.session_state:
                st.session_state.show_cfg_after = False

            if st.session_state.show_cfg_before:
                st.markdown("#### CFG do programa atual (antes de otimizar)")
                show_cfg(interp)
            elif st.session_state.show_cfg_after:
                st.markdown("#### CFG do programa após otimização")
                show_cfg(interp)
            else:
                st.info("Clique em **Mostrar CFG atual** ou **Aplicar optimize()** para visualizar o grafo.")
