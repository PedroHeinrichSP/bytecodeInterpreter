class HaltBreak(Exception):
    pass

class NotIntegerInput(Exception):
    pass

class LabelDoesntExist(Exception):
    pass

class VariableNotInitialized(Exception):
    pass

class Interpreter:
    def __init__(self):
        self.stack = [] 
        self.program = [] # tupla: opcode, args
        self.memory = {} # dict: variavel, valor
        self.labels = {} # dict: label, endereço
        self.sp = 0 # stack pointer (TEM QUE CONTAR DE 4 EM 4 POR LINHA)
        self.stack_max_size = 128
        pass

    def load_program(self, filename):
        with open(filename, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line: continue
                parts = line.split()
                try:
                    if parts[0] == "LABEL":
                        label_name = parts[1]
                        self.labels[label_name] = len(self.program) * 4
                    elif parts[0].endswith(":"):
                        label_name = parts[0].split(":")
                        self.labels[label_name[0]] = len(self.program) * 4
                    elif parts[1] == ":":
                        label_name = parts[0]
                        self.labels[label_name] = len(self.program) * 4
                except Exception:
                    pass
                self.program.append(parts)

    def run(self):
        while int(self.sp / 4) < len(self.program):
            instr = self.program[int(self.sp / 4)]
            opcode = instr[0]
            if instr[1:]:
                args = instr[1]
            else: args = "not used"
            try:
                self.execute(opcode, args)
            except HaltBreak:
                break
            except ZeroDivisionError:
                print(f"# error: div by zero")
                break
            except IndexError:
                print(f"# error: stack underflow")
                break
            except MemoryError:
                print(f"# error: stack overflow")
                break
            except NotIntegerInput:
                print(f"# error: input not a integer, try again")
                self.sp -= 1
            except LabelDoesntExist:
                print(f"# error: label does not exist at line {int((self.sp / 4) + 1)}")
            except VariableNotInitialized:
                print(f"# error: variable does not exist")

    def execute(self, opcode, args):
        match opcode:
            # Aritméticas e pilha:
            case "PUSH":
                if len(self.stack) < self.stack_max_size:
                    self.stack.append(args)
                else:
                    raise MemoryError()
            case "POP":
                try:
                    self.stack.pop()
                except IndexError:
                    raise IndexError()
            case "ADD":
                b = to_int32(int(self.stack.pop()))
                a = to_int32(int(self.stack.pop()))
                result = to_int32(a + b)
                self.stack.append(result)
            case "SUB":
                b = to_int32(int(self.stack.pop()))
                a = to_int32(int(self.stack.pop()))
                result = to_int32(a - b)
                self.stack.append(result)
            case "MUL":
                b = to_int32(int(self.stack.pop()))
                a = to_int32(int(self.stack.pop()))
                result = to_int32(a * b)
                self.stack.append(result)
            case "DIV":
                b = to_int32(int(self.stack.pop()))
                a = to_int32(int(self.stack.pop()))
                result = to_int32(int(a / b))
                self.stack.append(result)
            case "MOD":
                b = to_int32(int(self.stack.pop()))
                a = to_int32(int(self.stack.pop()))
                result = to_int32(a % b)
                self.stack.append(result)
            case "NEG":
                temp = to_int32(int(self.stack.pop()))
                result = to_int32(-temp)
                self.stack.append(result)
            # Memória (por enquanto usando a mesma lógica de label)
            case "STORE":
                temp = to_int32(int(self.stack.pop()))
                self.memory[args] = temp
            case "LOAD":
                if args not in self.memory:
                    raise VariableNotInitialized
                temp = self.memory[args]
                self.stack.append(temp)
            # Fluxo de controle
            case "JMP": # inconditional jump
                self.sp = self.labels[args]
                return
            case "JZ": # jump if zero
                boolean = int(self.stack.pop())
                if boolean == 0:
                    if args.isdigit():
                        self.sp = int(args) - 4
                    else:
                        try:
                            self.sp = self.labels[args]
                        except KeyError:
                            raise LabelDoesntExist()
            case "JNZ": # jump if not zero
                boolean = int(self.stack.pop())
                if boolean != 0:
                    if args.isdigit():
                        self.sp = int(args) - 4
                    else:
                        try:
                            self.sp = self.labels[args]
                        except KeyError:
                            raise LabelDoesntExist()
            case "HALT":
                raise HaltBreak()
            # Lógicas
            case "EQ": # equal
                b = int(self.stack.pop())
                a = int(self.stack.pop())
                if a == b:
                    self.stack.append(1)
                else:
                    self.stack.append(0)
            case "NEQ": # not equal
                b = int(self.stack.pop())
                a = int(self.stack.pop())
                if a != b:
                    self.stack.append(1)
                else:
                    self.stack.append(0)
            case "LT": # less than
                b = int(self.stack.pop())
                a = int(self.stack.pop())
                if a < b:
                    self.stack.append(1)
                else:
                    self.stack.append(0)
            case "GT": # greater than
                b = int(self.stack.pop())
                a = int(self.stack.pop())
                if a > b:
                    self.stack.append(1)
                else:
                    self.stack.append(0)
            case "LE": # less or equal
                b = int(self.stack.pop())
                a = int(self.stack.pop())
                if a <= b:
                    self.stack.append(1)
                else:
                    self.stack.append(0)
            case "GE": # greater or equal
                b = int(self.stack.pop())
                a = int(self.stack.pop())
                if a >= b:
                    self.stack.append(1)
                else:
                    self.stack.append(0)
            # Funções e IO
            case "CALL":
                # empilha endereço de retorno
                ret_addr = self.sp + 4
                self.stack.append(ret_addr)

                # salto para destino
                if args.isdigit():
                    self.sp = int(args)
                else:
                    try:
                        self.sp = self.labels[args]
                    except KeyError:
                        raise LabelDoesntExist()
                return  # evita sp += 4

            case "RET":
                try:
                    ret_addr = int(self.stack.pop())
                except IndexError:
                    raise IndexError()  # stack underflow de return

                self.sp = ret_addr
                return  # evita sp += 4
            case "PRINT":
                try:
                    temp = int(self.stack.pop())
                    print(temp)
                    self.stack.append(temp)
                except IndexError:
                    print("")
            case "READ": # TODO: are you sure?
                temp = input()
                try:
                    self.stack.append(int(temp))
                except Exception:
                    raise NotIntegerInput()
                pass
            case _:
                isLabel = False
                for label in self.labels:
                    if opcode.replace(":", "") == label or args == label:
                        isLabel = True
                if not isLabel: raise LabelDoesntExist()
        self.sp += 4

def to_int32(value: int) -> int:
    """Converte um inteiro para o comportamento de 32 bits com wrap-around."""
    value &= 0xFFFFFFFF  # mantém só os 32 bits menos significativos
    if value & 0x80000000:  # se o bit de sinal estiver ligado (negativo)
        value -= 0x100000000
    return value