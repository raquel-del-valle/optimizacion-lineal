#CONJUNTOS
set FRANJAS_TALLER;
set AUTOBUSES;

#DATOS
param Distancia {i in AUTOBUSES} >= 0;
param Cantidad_pasajeros {i in AUTOBUSES} >= 0;
param K_d >= 0;
param K_p >= 0;

#DATOS CALCULADOS
param h {i in AUTOBUSES} := K_d * Distancia[i] - K_p * Cantidad_pasajeros[i];

#VARIABLES DE DECISIÓN
var ASIGNADO {i in AUTOBUSES, j in FRANJAS_TALLER} binary;

#FUNCIÓN OBJETIVO
minimize TotalCost: 
    sum{i in AUTOBUSES} (K_p * Cantidad_pasajeros[i]) 
    + sum {i in AUTOBUSES, j in FRANJAS_TALLER} h[i] * ASIGNADO[i,j];

#RESTRICCIONES
#en cada franja se arregla como máximo un autobús
s.t. Max_un_bus_por_franja {j in FRANJAS_TALLER}: sum{i in AUTOBUSES} ASIGNADO[i,j] <=1;

#cada autobús solo es arreglado en una franja
s.t. Max_una_franja_por_bus {i in AUTOBUSES}: sum{j in FRANJAS_TALLER} ASIGNADO[i,j] <=1;

solve;

printf "TotalCost.val = %g\n", TotalCost;
printf "Coste_real = %g\n", TotalCost + sum{i in AUTOBUSES} K_p * Cantidad_pasajeros[i];
for {i in AUTOBUSES, j in FRANJAS_TALLER: ASIGNADO[i,j] > 0.5} {
    printf "Bus %s asignado a Franja-Taller %s\n", i, j;
}

display ASIGNADO;
display TotalCost;

end;
