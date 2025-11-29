from __future__ import annotations
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Any


@dataclass
class BasicBlock:
    id: int
    start: int               # índice de instrução inicial (0-based)
    end: int                 # índice de instrução final (0-based, inclusive)
    instructions: List[List[str]]
    successors: List[int] = field(default_factory=list)
    predecessors: List[int] = field(default_factory=list)


def to_int32(value: int) -> int:
    """Replica do comportamento de int32 com wrap-around (igual ao interpretador)."""
    value &= 0xFFFFFFFF
    if value & 0x80000000:
        value -= 0x100000000
    return value


def _extract_opcode_arg(instr: List[str]) -> Tuple[str, Optional[str]]:
    opcode = instr[0] if instr else ""
    arg = instr[1] if len(instr) > 1 else None
    return opcode, arg


def _extract_label_name(instr: List[str]) -> Optional[str]:
    """Extrai o nome de label de uma instrução do tipo:
    - LABEL foo
    - FOO:
    - FOO :
    """
    if not instr:
        return None
    try:
        if instr[0] == "LABEL" and len(instr) >= 2:
            return instr[1]
        if instr[0].endswith(":"):
            return instr[0].split(":")[0]
        if len(instr) >= 2 and instr[1] == ":":
            return instr[0]
    except Exception:
        return None
    return None


def _is_label_definition(instr: List[str]) -> bool:
    return _extract_label_name(instr) is not None


def _get_jump_target_address(arg: Optional[str], labels: Dict[str, int]) -> Optional[int]:
    """Retorna o endereço em bytes para um alvo de salto, se conhecido."""
    if arg is None:
        return None
    if arg.isdigit():
        return int(arg)
    return labels.get(arg)


# --------------------------------------------------------------------
# Construção de blocos básicos e CFG
# --------------------------------------------------------------------

def build_basic_blocks(program: List[List[str]], labels: Dict[str, int]) -> List[BasicBlock]:
    """Detecta blocos básicos a partir do programa e labels."""
    n = len(program)
    if n == 0:
        return []

    leaders = set()
    leaders.add(0)

    # todos os destinos de labels também são líderes
    for addr in labels.values():
        idx = addr // 4
        if 0 <= idx < n:
            leaders.add(idx)

    for i, instr in enumerate(program):
        opcode, arg = _extract_opcode_arg(instr)

        # labels começam bloco
        if _is_label_definition(instr):
            leaders.add(i)

        if opcode in {"JMP", "CALL"}:
            target_addr = _get_jump_target_address(arg, labels)
            if target_addr is not None:
                idx = target_addr // 4
                if 0 <= idx < n:
                    leaders.add(idx)
            if i + 1 < n:
                leaders.add(i + 1)
        elif opcode in {"JZ", "JNZ"}:
            target_addr = _get_jump_target_address(arg, labels)
            if target_addr is not None:
                idx = target_addr // 4
                if 0 <= idx < n:
                    leaders.add(idx)
            if i + 1 < n:
                leaders.add(i + 1)
        elif opcode in {"RET", "HALT"}:
            if i + 1 < n:
                leaders.add(i + 1)

    sorted_leaders = sorted(leaders)
    blocks: List[BasicBlock] = []
    for bi, start in enumerate(sorted_leaders):
        end = n - 1
        if bi + 1 < len(sorted_leaders):
            end = sorted_leaders[bi + 1] - 1
        if start <= end:
            block_instr = program[start:end + 1]
            blocks.append(
                BasicBlock(
                    id=bi,
                    start=start,
                    end=end,
                    instructions=[list(i) for i in block_instr],
                )
            )
    return blocks


def build_cfg(blocks: List[BasicBlock], program: List[List[str]], labels: Dict[str, int]) -> None:
    """Constroi o grafo de fluxo de controle (CFG) atualizando successors e predecessors."""
    if not blocks:
        return

    n = len(program)

    # mapa índice -> bloco
    index_to_block: Dict[int, BasicBlock] = {}
    for b in blocks:
        for idx in range(b.start, b.end + 1):
            index_to_block[idx] = b

    def block_of_index(i: int) -> Optional[BasicBlock]:
        return index_to_block.get(i)

    for b in blocks:
        b.successors.clear()
        b.predecessors.clear()

    for b in blocks:
        last_idx = b.end
        if not (0 <= last_idx < n):
            continue
        instr = program[last_idx]
        opcode, arg = _extract_opcode_arg(instr)

        def add_succ(target_idx: int) -> None:
            blk = block_of_index(target_idx)
            if blk is None:
                return
            if blk.id not in b.successors:
                b.successors.append(blk.id)

        if opcode == "JMP":
            target_addr = _get_jump_target_address(arg, labels)
            if target_addr is not None:
                target_idx = target_addr // 4
                add_succ(target_idx)
        elif opcode in {"JZ", "JNZ"}:
            target_addr = _get_jump_target_address(arg, labels)
            if target_addr is not None:
                target_idx = target_addr // 4
                add_succ(target_idx)
            # caminho de queda
            next_idx = b.end + 1
            if next_idx < n:
                add_succ(next_idx)
        elif opcode == "CALL":
            # caminho para função
            target_addr = _get_jump_target_address(arg, labels)
            if target_addr is not None:
                target_idx = target_addr // 4
                add_succ(target_idx)
            # retorno continua no próximo bloco (aproximação)
            next_idx = b.end + 1
            if next_idx < n:
                add_succ(next_idx)
        elif opcode in {"RET", "HALT"}:
            # sem sucessores
            pass
        else:
            # fluxo sequencial normal
            next_idx = b.end + 1
            if next_idx < n:
                add_succ(next_idx)

    # preencher predecessores
    id_to_block: Dict[int, BasicBlock] = {b.id: b for b in blocks}
    for b in blocks:
        for succ_id in b.successors:
            succ = id_to_block.get(succ_id)
            if succ is not None and b.id not in succ.predecessors:
                succ.predecessors.append(b.id)


def remove_unreachable_blocks(blocks: List[BasicBlock]) -> List[BasicBlock]:
    """Remove blocos inalcançáveis a partir do bloco 0."""
    if not blocks:
        return []

    id_to_block: Dict[int, BasicBlock] = {b.id: b for b in blocks}
    reachable: set[int] = set()
    stack: List[int] = [blocks[0].id]

    while stack:
        bid = stack.pop()
        if bid in reachable:
            continue
        reachable.add(bid)
        b = id_to_block.get(bid)
        if b is None:
            continue
        for succ in b.successors:
            if succ not in reachable:
                stack.append(succ)

    new_blocks = [b for b in blocks if b.id in reachable]
    # reindexar ids
    old_to_new: Dict[int, int] = {b.id: i for i, b in enumerate(new_blocks)}
    for b in new_blocks:
        old_id = b.id
        b.id = old_to_new[old_id]
        b.successors = [old_to_new[s] for s in b.successors if s in old_to_new]
        b.predecessors = [old_to_new[p] for p in b.predecessors if p in old_to_new]

    return new_blocks


# --------------------------------------------------------------------
# Propagação de constantes local (por bloco)
# --------------------------------------------------------------------

def _is_int_literal(s: Optional[str]) -> bool:
    if s is None:
        return False
    try:
        int(s)
        return True
    except Exception:
        return False


def propagate_constants_in_block(block: BasicBlock) -> None:
    """Propagação de constantes simples por bloco:
    - LOAD de variável com valor constante vira PUSH literal
    - Faz constant folding em padrões PUSH c1; PUSH c2; OP -> PUSH resultado
    """
    new_instrs: List[List[str]] = []
    const_vars: Dict[str, Optional[int]] = {}

    def try_fold_binary(opcode: str) -> bool:
        # tenta transformar PUSH a, PUSH b, OP -> PUSH result
        if len(new_instrs) < 2:
            return False
        i2 = new_instrs[-1]
        i1 = new_instrs[-2]
        if i1[0] != "PUSH" or i2[0] != "PUSH":
            return False
        if not (_is_int_literal(i1[1] if len(i1) > 1 else None) and
                _is_int_literal(i2[1] if len(i2) > 1 else None)):
            return False
        a = int(i1[1])
        b = int(i2[1])

        # remover os pushes antigos
        new_instrs.pop()
        new_instrs.pop()

        # calcular resultado
        if opcode == "ADD":
            res = to_int32(a + b)
        elif opcode == "SUB":
            res = to_int32(a - b)
        elif opcode == "MUL":
            res = to_int32(a * b)
        elif opcode == "DIV":
            if b == 0:
                # não folda divisão por zero
                new_instrs.append(i1)
                new_instrs.append(i2)
                return False
            res = to_int32(int(a / b))
        elif opcode == "MOD":
            if b == 0:
                new_instrs.append(i1)
                new_instrs.append(i2)
                return False
            res = to_int32(a % b)
        elif opcode == "EQ":
            res = 1 if a == b else 0
        elif opcode == "NEQ":
            res = 1 if a != b else 0
        elif opcode == "LT":
            res = 1 if a < b else 0
        elif opcode == "GT":
            res = 1 if a > b else 0
        elif opcode == "LE":
            res = 1 if a <= b else 0
        elif opcode == "GE":
            res = 1 if a >= b else 0
        else:
            # opcode não tratado
            new_instrs.append(i1)
            new_instrs.append(i2)
            return False

        new_instrs.append(["PUSH", str(res)])
        return True

    def try_fold_unary_neg() -> bool:
        if not new_instrs:
            return False
        last = new_instrs[-1]
        if last[0] != "PUSH":
            return False
        if not _is_int_literal(last[1] if len(last) > 1 else None):
            return False
        v = int(last[1])
        new_instrs.pop()
        res = to_int32(-v)
        new_instrs.append(["PUSH", str(res)])
        return True

    for instr in block.instructions:
        opcode, arg = _extract_opcode_arg(instr)

        # labels são copiadas sem alteração
        if _is_label_definition(instr):
            new_instrs.append(list(instr))
            continue

        if opcode == "PUSH":
            new_instrs.append([opcode, arg] if arg is not None else [opcode])

        elif opcode == "STORE":
            # padrão: PUSH c; STORE x -> x é constante
            var_name = arg
            if new_instrs and new_instrs[-1][0] == "PUSH":
                last = new_instrs[-1]
                lit = last[1] if len(last) > 1 else None
                if _is_int_literal(lit) and var_name is not None:
                    const_vars[var_name] = int(lit)
                else:
                    if var_name is not None:
                        const_vars[var_name] = None
            else:
                if var_name is not None:
                    const_vars[var_name] = None
            new_instrs.append([opcode, arg] if arg is not None else [opcode])

        elif opcode == "LOAD":
            var_name = arg
            if var_name is not None and var_name in const_vars and const_vars[var_name] is not None:
                # substitui LOAD por PUSH constante
                new_instrs.append(["PUSH", str(const_vars[var_name])])
            else:
                new_instrs.append([opcode, arg] if arg is not None else [opcode])

        elif opcode in {"ADD", "SUB", "MUL", "DIV", "MOD",
                        "EQ", "NEQ", "LT", "GT", "LE", "GE"}:
            if not try_fold_binary(opcode):
                new_instrs.append([opcode] if arg is None else [opcode, arg])

        elif opcode == "NEG":
            if not try_fold_unary_neg():
                new_instrs.append([opcode] if arg is None else [opcode, arg])

        else:
            # qualquer outra instrução copia direto
            new_instrs.append(list(instr))

    block.instructions = new_instrs


# --------------------------------------------------------------------
# Reconstrução do programa e labels
# --------------------------------------------------------------------

def rebuild_program_from_blocks(
    blocks: List[BasicBlock],
    old_labels: Dict[str, int],
) -> Tuple[List[List[str]], Dict[str, int]]:
    """Reconstrói program e labels a partir dos blocos otimizados."""
    new_program: List[List[str]] = []
    new_labels: Dict[str, int] = {}

    # mapear endereço antigo -> nome de label (para reescrever saltos numéricos)
    addr_to_label: Dict[int, str] = {addr: name for name, addr in old_labels.items()}

    # mapeia índice antigo -> novo índice para possíveis ajustes
    old_index_to_new: Dict[int, int] = {}

    # blocos em ordem de início original
    ordered_blocks = sorted(blocks, key=lambda b: b.start)

    current_new_index = 0
    for b in ordered_blocks:
        for offset, instr in enumerate(b.instructions):
            old_idx = b.start + offset
            old_index_to_new[old_idx] = current_new_index

            # se for definição de label, registra novo endereço
            label_name = _extract_label_name(instr)
            if label_name is not None:
                new_labels[label_name] = current_new_index * 4

            new_program.append(list(instr))
            current_new_index += 1

    # agora ajusta saltos numéricos para usar labels quando possível
    for instr in new_program:
        opcode, arg = _extract_opcode_arg(instr)
        if opcode in {"JMP", "JZ", "JNZ", "CALL"} and arg is not None and arg.isdigit():
            old_addr = int(arg)
            if old_addr in addr_to_label:
                # substitui por label simbólico
                label_name = addr_to_label[old_addr]
                instr[1] = label_name
            else:
                # tenta re-mapear numericamente
                target_old_idx = old_addr // 4
                new_idx = old_index_to_new.get(target_old_idx)
                if new_idx is not None:
                    instr[1] = str(new_idx * 4)
                # se não achar, deixa como está (melhor esforço)

    return new_program, new_labels


# --------------------------------------------------------------------
# Função principal de otimização
# --------------------------------------------------------------------

def optimize_program(
    program: List[List[str]],
    labels: Dict[str, int],
) -> Tuple[List[List[str]], Dict[str, int], List[BasicBlock]]:
    """Executa otimizações: blocos básicos, remoção de código morto e propagação de constantes."""
    if not program:
        return program, labels, []

    # cópias para não mexer nos originais
    prog_copy = [list(instr) for instr in program]
    labels_copy = dict(labels)

    blocks = build_basic_blocks(prog_copy, labels_copy)
    build_cfg(blocks, prog_copy, labels_copy)
    blocks = remove_unreachable_blocks(blocks)

    # propagação de constantes por bloco
    for b in blocks:
        propagate_constants_in_block(b)

    new_program, new_labels = rebuild_program_from_blocks(blocks, labels_copy)
    return new_program, new_labels, blocks


def optimize(interpreter: Any) -> None:
    """Wrapper conveniente para usar dentro do interpretador."""
    new_program, new_labels, _ = optimize_program(interpreter.program, interpreter.labels)
    interpreter.program = new_program
    interpreter.labels = new_labels
    # reposiciona ponteiro de instrução
    if hasattr(interpreter, "sp"):
        interpreter.sp = 0
