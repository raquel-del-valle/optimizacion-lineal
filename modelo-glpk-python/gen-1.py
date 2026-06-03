#!/usr/bin/env python3
import os, sys, subprocess, tempfile, re

MODEL_FILENAME = "parte-2-1.mod"


def resolve_path(arg: str, script_dir: str) -> str:
    """Devuelve ruta absoluta: si no hay carpeta, resuelve relativa a la del script."""
    d = os.path.dirname(arg)
    if d == "":
        return os.path.abspath(os.path.join(script_dir, arg))
    return os.path.abspath(arg)


def parse_input_file(path: str):
    """Formato (.in):
       n m
       K_d K_p
       d1 ... dm
       p1 ... pm
       Devuelve: n (franjas), m (autobuses), Distancias[], Pasajeros[], K_d, K_p
    """
    # Tokenizar líneas no vacías ni comentadas
    with open(path, "r", encoding="utf-8") as f:
        toks = []
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            toks.extend(line.split())

    it = iter(toks)

    # Cabecera n, m
    try:
        n = int(next(it))
        m = int(next(it))
    except StopIteration:
        raise ValueError("Entrada incompleta: faltan n (franjas) y m (autobuses).")

    # Coeficientes K_d y K_p
    try:
        K_d = float(next(it))
        K_p = float(next(it))
    except StopIteration:
        raise ValueError("Faltan K_d y K_p después de n y m.")

    # Distancias
    Dist = []
    for _ in range(m):
        try:
            Dist.append(float(next(it)))
        except StopIteration:
            raise ValueError(f"Faltan distancias: esperados {m} valores.")

    # Pasajeros
    Pas = []
    for _ in range(m):
        try:
            Pas.append(float(next(it)))
        except StopIteration:
            raise ValueError(f"Faltan pasajeros: esperados {m} valores.")

    return n, m, Dist, Pas, K_d, K_p


def write_dat_file(dat_path: str, n: int, m: int, Dist, Pas, K_d, K_p):
    """Escribe el .dat con FRANJAS_TALLER, AUTOBUSES y parámetros asociados."""
    AUTOBUSES = [f"a{i}" for i in range(1, m + 1)]
    FRANJAS_TALLER = [f"ft{j}" for j in range(1, n + 1)]

    os.makedirs(os.path.dirname(dat_path) or ".", exist_ok=True)
    with open(dat_path, "w", encoding="utf-8") as f:
        f.write("data;\n\n")

        # Conjuntos
        f.write("set AUTOBUSES := " + " ".join(AUTOBUSES) + ";\n")
        f.write("set FRANJAS_TALLER := " + " ".join(FRANJAS_TALLER) + ";\n\n")

        # Distancias
        f.write("param Distancia :=\n")
        for i, name in enumerate(AUTOBUSES):
            f.write(f" {name} {Dist[i]}\n")
        f.write(";\n\n")

        # Pasajeros
        f.write("param Cantidad_pasajeros :=\n")
        for i, name in enumerate(AUTOBUSES):
            f.write(f" {name} {Pas[i]}\n")
        f.write(";\n\n")

        # Coeficientes
        f.write(f"param K_d := {K_d};\n")
        f.write(f"param K_p := {K_p};\n\n")
        f.write("end;\n")


def run_glpk(model_path: str, dat_path: str, work_dir: str):
    """Ejecuta glpsol y devuelve rutas + stdout capturado."""
    sol_path = os.path.join(work_dir, "solution.sol")
    log_path = os.path.join(work_dir, "glpk.log")

    #Comando a ejecutar
    cmd = ["glpsol", "-m", model_path, "-d", dat_path, "-w", sol_path, "-o", log_path]
    
    # Ejecutar capturando stdout/stderr
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    # Si hay error en GLPK, se muestra diagnóstico y se aborta
    if res.returncode != 0:
        sys.stderr.write(res.stdout + "\n" + res.stderr + "\n")
        raise RuntimeError("glpsol ha devuelto un código de error.")

    return sol_path, log_path, res.stdout


def parse_solution(sol_path: str, log_path: str, stdout_text: str):
    #FUNCIÓN OBJETIVO
    obj = None
    num_pat = r"([\-+0-9.eE]+)"

    # display/printf en stdout: "Coste_real = <num>"
    re_coste_real = re.compile(r"\bCoste_real\s*=\s*" + num_pat)
    for line in stdout_text.splitlines():
        m = re_coste_real.search(line)
        if m:
            obj = float(m.group(1))
            break

    # si no existe, buscar TotalCost.val
    if obj is None:
        re_totalcost = re.compile(r"\bTotalCost(?:\.val)?\s*=\s*" + num_pat)
        for line in stdout_text.splitlines():
            m = re_totalcost.search(line)
            if m:
                obj = float(m.group(1))
                break

    # último recurso, línea “Objective: … = …”
    if obj is None:
        re_obj = re.compile(r"Objective:\s+\S+\s*=\s*" + num_pat)
        for line in stdout_text.splitlines():
            m = re_obj.search(line)
            if m:
                obj = float(m.group(1))
                break

    if obj is None:
        raise RuntimeError("No se pudo leer el valor del coste real.")

    # ASIGNACIONES
    assignments = []

    # Capturar printf del modelo
    re_asg = re.compile(r"Bus\s+(\S+)\s+asignado\s+a\s+Franja-?Taller\s+(\S+)", re.IGNORECASE)
    for line in stdout_text.splitlines():
        m = re_asg.search(line.strip())
        if m:
            assignments.append((m.group(1), m.group(2)))

    # Si no hubo printf, leer del .sol (ASIGNADO[a,b] = 1)
    if not assignments and os.path.exists(sol_path):
        with open(sol_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                if "ASIGNADO[" in line and "1" in line:
                    try:
                        head = line.strip().split()[1] if line.strip().startswith("1") else line.strip().split()[0]
                        idx = head[len("ASIGNADO["):-1]
                        bus, ft = [s.strip() for s in idx.split(",")]
                        if "1" in line.split():
                            assignments.append((bus, ft))
                    except Exception:
                        pass

    return obj, assignments


def count_vars_cons(n: int, m: int):
    """Cuenta variables y restricciones para imprimirlas"""
    num_vars = n * m
    num_cons = n + m
    return num_vars, num_cons


def main():
    if len(sys.argv) != 3:
        print("Uso: gen-1.py <fichero-entrada.in> <fichero-salida.dat>", file=sys.stderr)
        sys.exit(1)

    # carpeta del script y rutas absolutas
    script_dir = os.path.abspath(os.path.dirname(__file__))
    in_path = resolve_path(sys.argv[1], script_dir)
    dat_path = resolve_path(sys.argv[2], script_dir)
    model_path = os.path.join(script_dir, MODEL_FILENAME)

    # leer .in
    n, m, Dist, Pas, K_d, K_p = parse_input_file(in_path)

    # escribir .dat para GLPK
    write_dat_file(dat_path, n, m, Dist, Pas, K_d, K_p)

    # ejecutar GLPK y parsear salida
    with tempfile.TemporaryDirectory() as tmpd:
        sol_path, log_path, stdout_text = run_glpk(model_path, dat_path, tmpd)
        obj, asign = parse_solution(sol_path, log_path, stdout_text)

    # Contar variables y restricciones
    nvars, ncons = count_vars_cons(n, m)

    # salida por stdout
    print(f"{obj} {nvars} {ncons}")
    assigned = {bus: ft for bus, ft in asign}
    for i in range(1, m + 1):
        name = f"a{i}"
        if name in assigned:
            print(f"Bus {name} asignado a Franja-Taller {assigned[name]}")
        else:
            print(f"Bus {name} sin asignar")


if __name__ == "__main__":
    main()
