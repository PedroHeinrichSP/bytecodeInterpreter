import os
from interpreter import Interpreter

def run_tests():
    base_dir = os.path.join(os.path.dirname(__file__), "tests")
    in_dir = os.path.join(base_dir, "in")
    out_dir = os.path.join(base_dir, "out")

    # Lista de arquivos de entrada (in*)
    input_files = sorted(f for f in os.listdir(in_dir) if f.startswith("in"))


    for file in input_files:
        test_name = os.path.splitext(file)[0].replace("in", "")
        input_path = os.path.join(in_dir, file)
        output_path = os.path.join(out_dir, f"out{test_name}")

        print(f"\nExecutando teste {file}...")
        print("Saída obtida:")
        
        itpt = Interpreter()
        itpt.load_program(input_path)
        itpt.run()

        print("Saída esperada:")
        if not os.path.exists(output_path):
            print(f"Aviso: arquivo de saída esperado '{output_path}' não encontrado.")
            continue
        with open(output_path, "r", encoding="utf-8") as f:
            expected_output = f.read().strip()
        print(expected_output or "")

if __name__ == "__main__":
    run_tests()