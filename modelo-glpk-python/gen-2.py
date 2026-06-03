#!/usr/bin/env python3
import os, sys, subprocess, tempfile, re
from math import comb

MODEL_FILENAME = "parte-2-2.mod"

def resolve_path(arg: str, script_dir: str) -> str:
    """Devuelve ruta absoluta: si no hay carpeta, resuelve relativa a la del script."""
    d = os.path.dirname(arg)
    if d == "":
        return os.path.abspath(os.path.join(script_dir, arg))
    return os.path.abspath(arg)

def parse_input_file(path: str):
    """Formato (.in):
       n m u
       m filas de m -> C (clientes comunes entre autobuses)
       n filas de u -> O (franjas x talleres)
       Devuelve: n, m, u, C (1-index, m x m), O (1-index, n x u)
    """
    with open(path, "r", encoding="utf-8") as f:
        lines = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]        
        
    it = iter(lines)
    # Cabecera n, m, u
    try:
        cabecera = next(it).split()
        n = int(cabecera[0])
        m = int(cabecera[1])
        u = int(cabecera[2])
    except Exception:
        raise ValueError("Entrada incompleta: faltan n, m, u")

    # Matriz C: m filas
    C = [[0]*(m+1) for _ in range(m+1)]
    for i in range(1, m+1):
        try:
            row = next(it).split()
            if len(row) != m:
                raise ValueError(f"Fila {i} de la matriz C tiene {len(row)} elementos, se esperaban {m}")
            for j in range(1, m+1):
                C[i][j] = int(row[j-1])
        except StopIteration:
            raise ValueError("Entrada incompleta: faltan elementos en C (m*m).")

    # Matriz O: n filas de u elementos
    O = [[0] * (u + 1) for _ in range(n + 1)]  # 1-index
    for i in range(1, n+1):
        try:
            row = next(it).split()
            if len(row) != u:
                raise ValueError(f"Fila {i} de la matriz O tiene {len(row)} elementos, se esperaban {u}")
            for j in range(1, u+1):
                O[i][j] = int(row[j-1])
        except StopIteration:
            raise ValueError(f"Faltan filas en la matriz O (esperadas {n}, hay menos)")

    if len(O) - 1 != n:
        raise ValueError("La matriz O no tiene el número correcto de filas.")

    return n, m, u, C, O

def validate_instance(n, m, u, C, O):
    """Valida que O sea binaria, que haya huecos suficientes y que C no tenga negativos."""
    # O ∈ {0,1}
    for i in range(1, n+1):
        for j in range(1, u+1):
            if O[i][j] not in (0, 1):
                raise ValueError(f"param O[{i},{j}] debe ser 0/1 y es {O[i][j]}")

    # Debe haber al menos m huecos (uno por autobús)
    huecos = sum(O[i][j] for i in range(1, n+1) for j in range(1, u+1))
    if huecos < m:
        raise ValueError(f"Instancia infactible: huecos={huecos} < autobuses={m}")

    # C no negativa
    for i in range(1, m+1):
        for j in range(1, m+1):
            if C[i][j] < 0:
                raise ValueError(f"param C[{i},{j}] negativo: {C[i][j]}")

def write_dat_file(dat_path: str, n: int, m: int, u: int, C, O):
    """Escribe el .dat con FRANJAS, AUTOBUSES, TALLERES y PAR (pares sin duplicados)."""
    S = [f"s{i}" for i in range(1, n+1)]
    A = [f"a{i}" for i in range(1, m+1)]
    T = [f"t{i}" for i in range(1, u+1)]
    PAR = [(A[p-1], A[q-1]) for p in range(1, m+1) for q in range(p+1, m+1)]

    os.makedirs(os.path.dirname(dat_path) or ".", exist_ok=True)
    with open(dat_path, "w", encoding="utf-8") as f:
        f.write("data;\n\n")
        # Conjuntos
        f.write("set FRANJAS := " + " ".join(S) + ";\n")
        f.write("set AUTOBUSES := " + " ".join(A) + ";\n")
        f.write("set TALLERES := " + " ".join(T) + ";\n\n")
        f.write("set PAR := " + " ".join(f"({p},{q})" for (p,q) in PAR) + ";\n\n")
        # Matriz C (AUTOBUSES x AUTOBUSES)
        f.write("param C :")
        for col in A:
            f.write(f" {col}")
        f.write(" :=\n")
        for i_idx, i_name in enumerate(A, start=1):
            f.write(f"{i_name} ")
            f.write(" ".join(str(C[i_idx][j_idx]) for j_idx in range(1, m+1)))
            f.write("\n")
        f.write(";\n\n")
        # Matriz O (FRANJAS x TALLERES)
        f.write("param O :")
        for j_name in T:
            f.write(f" {j_name}")
        f.write(" :=\n")
        for i_idx, i_name in enumerate(S, start=1):
            f.write(f"{i_name} ")
            f.write(" ".join(str(O[i_idx][j_idx]) for j_idx in range(1, u+1)))
            f.write("\n")
        f.write(";\n\nend;\n")

def run_glpk(model_path: str, dat_path: str, work_dir: str):
    """Ejecuta glpsol y devuelve rutas + stdout capturado."""
    sol_path = os.path.join(work_dir, "solution.sol")
    log_path = os.path.join(work_dir, "glpk.log")
    cmd = ["glpsol", "-m", model_path, "-d", dat_path, "-w", sol_path, "-o", log_path]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        sys.stderr.write(res.stdout + "\n" + res.stderr + "\n")
        raise RuntimeError("glpsol ha devuelto un código de error.")
    return sol_path, log_path, res.stdout

def parse_solution(sol_path: str, log_path: str, stdout_text: str):
    #FUNCIÓN OBJETIVO
    obj = None
    num_pat = r"([\-+0-9.eE]+)"
    # display/printf del objetivo en stdout
    re_disp_obj = re.compile(r"\bPerdidasTotal(?:\.val)?\s*=\s*" + num_pat)
    for line in stdout_text.splitlines():
        m = re_disp_obj.search(line)
        if m:
            obj = float(m.group(1))
            break
    # línea estándar: "Objective: <name> = <num>"
    if obj is None:
        re_obj = re.compile(r"Objective:\s+\S+\s*=\s*([\-+0-9.eE]+)")
        for line in stdout_text.splitlines():
            m = re_obj.search(line)
            if m:
                obj = float(m.group(1))
                break
    # último recurso, busca en el log
    if obj is None and os.path.exists(log_path):
        with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                m = re_disp_obj.search(line) or re_obj.search(line)
                if m:
                    obj = float(m.group(1))
                    break
    if obj is None:
        raise RuntimeError("No se pudo leer el valor de la función objetivo.")
    # ASIGNACIONES 
    assignments = []
    re_bus = re.compile(r"^Bus\s+(\S+)\s+->\s+Franja\s+(\S+)\s+a\s+Taller\s+(\S+)")
    for line in stdout_text.splitlines():
        m = re_bus.search(line.strip())
        if m:
            k, i, j = m.group(1), m.group(2), m.group(3)
            assignments.append((i, j, k))
    if not assignments:
        re_disp_asg = re.compile(r"ASIGNADO_FT\[(\S+),(\S+),(\S+)\]\.val\s*=\s*([\-+0-9.eE]+)")
        for line in stdout_text.splitlines():
            m = re_disp_asg.search(line)
            if m and float(m.group(4)) > 0.5:
                assignments.append((m.group(1), m.group(2), m.group(3)))
    if not assignments and os.path.exists(log_path):
        re_disp_asg = re.compile(r"ASIGNADO_FT\[(\S+),(\S+),(\S+)\]\.val\s*=\s*([\-+0-9.eE]+)")
        with open(log_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                m = re_disp_asg.search(line)
                if m and float(m.group(4)) > 0.5:
                    assignments.append((m.group(1), m.group(2), m.group(3)))
    if not assignments and os.path.exists(sol_path):
        re_var1 = re.compile(r"^\s*\d+\s+ASIGNADO_FT\[(\S+),(\S+),(\S+)\]\s+\*\s+([\-+0-9.eE]+)")
        re_var2 = re.compile(r"^\s*\d+\s+ASIGNADO_FT\[(\S+),(\S+),(\S+)\]\s+([\-+0-9.eE]+)")
        with open(sol_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                m = re_var1.search(line) or re_var2.search(line)
                if m and float(m.group(4)) > 0.5:
                    assignments.append((m.group(1), m.group(2), m.group(3)))
    assignments.sort(key=lambda t: (t[2], t[0], t[1]))
    return obj, assignments

def count_vars_cons(n: int, m: int, u: int):
    pairs = comb(m, 2)
    num_vars = n*u*m + n*m + n*pairs
    num_cons = (n*u) + m + (n*m) + 3*n*pairs
    return num_vars, num_cons

def main():
    if len(sys.argv) != 3:
        print("Uso: gen-2.py <fichero-entrada.in> <fichero-salida.dat>", file=sys.stderr)
        sys.exit(1)
    script_dir = os.path.abspath(os.path.dirname(__file__))
    in_path = resolve_path(sys.argv[1], script_dir)
    dat_path = resolve_path(sys.argv[2], script_dir)
    model_path = os.path.join(script_dir, MODEL_FILENAME)
    n, m, u, C, O = parse_input_file(in_path)
    try:
        validate_instance(n, m, u, C, O)
    except ValueError as e:
        print(f"[error validación] {e}", file=sys.stderr)
        sys.exit(2)
    write_dat_file(dat_path, n, m, u, C, O)
    with tempfile.TemporaryDirectory() as tmpd:
        sol_path, log_path, stdout_text = run_glpk(model_path, dat_path, tmpd)
        obj, asign = parse_solution(sol_path, log_path, stdout_text)
    nvars, ncons = count_vars_cons(n, m, u)
    print(f"{obj} {nvars} {ncons}")
    for (i, j, k) in asign:
        print(f"Bus {k} -> Franja {i} a Taller {j}")

if __name__ == "__main__":
    main()
