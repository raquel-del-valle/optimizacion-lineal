# 2.2.2 – Franjas + Talleres (minimiza pérdidas de clientes)

#CONJUNTOS
set FRANJAS;            
set AUTOBUSES;
set TALLERES;
#se utiliza PAR para evitar la duplicación de pares "pq" "qp"
set PAR within {AUTOBUSES, AUTOBUSES};

#DATOS
param C {p in AUTOBUSES, q in AUTOBUSES} >= 0, default 0;		# clientes comunes 
param O {i in FRANJAS, j in TALLERES}, integer, >=0, <=1, default 0;	# disponibilidad franja i en taller j; o[i,j]

#VARIABLES DE DECISIÓN
var ASIGNADO_FT {i in FRANJAS, j in TALLERES, k in AUTOBUSES} binary;	# bus k en franja i del taller j
var ASIGNADO_F {i in FRANJAS, k in AUTOBUSES} binary;			# bus k está en franja i (en algún taller)
var COINCIDENCIA {i in FRANJAS, (p,q) in PAR} binary;			# pareja coincide en franja

#FUNCIÓN OBJETIVO
minimize PerdidasTotal:
	sum{i in FRANJAS, (p,q) in PAR} C[p,q] * COINCIDENCIA[i,p,q];

#RESTRICCIONES
#como mucho un autobús por franja y solo si está disponible
s.t. Max_Un_Bus_Por_Franja_Disponible {i in FRANJAS, j in TALLERES}:
    sum {k in AUTOBUSES} ASIGNADO_FT[i,j,k] <= O[i,j];

#cada autobús debe ser asignado únuicamente a una franja de un taller
s.t. Una_Franja_Por_Bus {k in AUTOBUSES}:
    sum {i in FRANJAS, j in TALLERES} ASIGNADO_FT[i,j,k] = 1;

#autobús es arreglado en una franja de algún taller
s.t. Definicion_ASIGNADO_F {i in FRANJAS, k in AUTOBUSES}:
    ASIGNADO_F[i,k] = sum {j in TALLERES} ASIGNADO_FT[i,j,k];

# COINCIDENCIA[i,p,q] vale 1 si ASIGNADO_F[i,p] Y ASIGNADO_F[i,q] valen 1, si no, vale 0
s.t. AND1 {i in FRANJAS, (p,q) in PAR}:
    COINCIDENCIA[i,p,q] <= ASIGNADO_F[i,p];

s.t. AND2 {i in FRANJAS, (p,q) in PAR}: 
    COINCIDENCIA[i,p,q] <= ASIGNADO_F[i,q];

s.t. AND3 {i in FRANJAS, (p,q) in PAR}: 
    COINCIDENCIA[i,p,q] >= ASIGNADO_F[i,p] + ASIGNADO_F[i,q] - 1;


solve;

display PerdidasTotal;
display ASIGNADO_FT;

#para ver las asignaciones impresas por pantalla
for {k in AUTOBUSES, i in FRANJAS, j in TALLERES: ASIGNADO_FT[i,j,k] > 0.5} {
    printf "Bus %s -> Franja %s a Taller %s\n", k, i, j;
}

end;
