import heapq
import math
import csv
from collections import deque, defaultdict
import random
from datetime import datetime

# ====================================================================
# Funciones Auxiliares para Datos y Geometría
# ====================================================================

def leer_coordenadas(nombre_archivo='coordenadas_clientes.csv'):
    """Lee las coordenadas de los nodos del CSV con tu estructura."""
    coords = {}
    tipos = {}
    try:
        with open(nombre_archivo, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for fila in reader:
                node_id = fila['ID_Nodo']
                coords[node_id] = (int(fila['Coord_X']), int(fila['Coord_Y']))
                tipos[node_id] = fila['Tipo']
        
        print(f"✅ Cargadas {len(coords)} ubicaciones del mapa")
        print(f"    - Base: {len([t for t in tipos.values() if t == 'Base'])}")
        print(f"    - Restaurantes: {len([t for t in tipos.values() if t == 'Restaurante'])}")
        print(f"    - Clientes: {len([t for t in tipos.values() if t == 'Cliente'])}")
        
        return coords, tipos
    except FileNotFoundError:
        print(f"ERROR: Archivo de coordenadas '{nombre_archivo}' no encontrado.")
        return None, None

def leer_pedidos(nombre_archivo='pedidos_del_dia.csv'):
    """Lee los detalles de los pedidos del CSV con tu estructura."""
    pedidos = {}
    try:
        with open(nombre_archivo, mode='r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for fila in reader:
                pedidos[fila['ID_Pedido']] = {
                    'Restaurante_ID': fila['ID_Restaurante'],
                    'Nombre_Restaurante': fila['Nombre_Restaurante'],
                    'Cliente_Nodo': fila['Nodo_Mapa'],
                    'Gasto': float(fila['Gasto_Total']),
                    'ID_Cliente': fila['ID_Cliente'],
                    'Nombre_Cliente': f"{fila['Nombre']} {fila['Apellido']}",
                    'Direccion': fila['Direccion'],
                    'Metodo_Pago': fila['Pago'],
                    'Asignado_A': None,
                    'Completado': False,
                    'Tiempo_Entrega': None,
                    'Evento': None,
                    'Cobrado': True,
                    'Propina': 0.0
                }
        print(f"✅ Cargados {len(pedidos)} pedidos con información completa de clientes")
        return pedidos
    except FileNotFoundError:
        print(f"ERROR: Archivo de pedidos '{nombre_archivo}' no encontrado.")
        return None

def generar_repartidores(num_repartidores, base_nodo, coords):
    """Genera un Diccionario de Repartidores (Tabla Hash)."""
    repartidores = {}
    for i in range(1, num_repartidores + 1):
        rep_id = f'REP{i:02d}'
        repartidores[rep_id] = {
            'coord_nodo': base_nodo,
            'coord_xy': coords.get(base_nodo),
            'carga_actual': 0,
            'pedidos': [],
            'ruta_actual': [],
            'distancia_recorrida': 0.0,
            'pedidos_entregados': 0,
            'pedidos_perdidos': 0,
            'karma': 0,
            'ingresos_generados': 0.0,
            'problemas_reportados': 0,
            'propinas_totales': 0.0,
            'clientes_satisfechos': 0
        }
    return repartidores

def calcular_distancia(coord1, coord2):
    """Calcula la distancia Euclidiana entre dos coordenadas."""
    x1, y1 = coord1
    x2, y2 = coord2
    return math.sqrt((x2 - x1)**2 + (y2 - y1)**2)

# ====================================================================
# SISTEMA DE PROPINAS SIMPLIFICADO Y REALISTA
# ====================================================================

class SistemaPropinas:
    def __init__(self):
        # Probabilidades más realistas
        self.probabilidades_propina = {
            'SIN_PROPINA': 0.40,    # 40% - No dan propina
            'PROPINA_BAJA': 0.45,   # 45% - $1-3
            'PROPINA_MEDIA': 0.12,  # 12% - $4-6  
            'PROPINA_ALTA': 0.03    # 3% - $7-10 (raro)
        }
        
        self.rangos_propina = {
            'SIN_PROPINA': (0, 0),
            'PROPINA_BAJA': (1, 3),
            'PROPINA_MEDIA': (4, 6),
            'PROPINA_ALTA': (7, 10)
        }
    
    def calcular_propina_realista(self):
        """
        Calcula propinas de forma más realista:
        - 40%: Sin propina
        - 45%: $1-3 (propina baja)
        - 12%: $4-6 (propina media)
        - 3%: $7-10 (propina alta - raro)
        """
        numero_aleatorio = random.random()
        probabilidad_acumulada = 0
        
        for categoria, probabilidad in self.probabilidades_propina.items():
            probabilidad_acumulada += probabilidad
            if numero_aleatorio <= probabilidad_acumulada:
                min_prop, max_prop = self.rangos_propina[categoria]
                if categoria == 'SIN_PROPINA':
                    return 0
                else:
                    # Propina exacta (sin decimales) dentro del rango
                    return random.randint(min_prop, max_prop)
        
        return 0  # Por defecto, sin propina
    
    def aplicar_propina(self, pedido_id, repartidor_id, pedidos, repartidores):
        """
        Aplica una propina realista al pedido.
        """
        propina = self.calcular_propina_realista()
        
        if propina > 0:
            # Aplicar propina al pedido
            pedidos[pedido_id]['Propina'] = propina
            
            # Actualizar estadísticas del repartidor
            repartidores[repartidor_id]['propinas_totales'] += propina
            repartidores[repartidor_id]['clientes_satisfechos'] += 1
            repartidores[repartidor_id]['ingresos_generados'] += propina
            
            # Mostrar información simple de la propina
            if propina >= 7:
                print(f"    💎 **¡PROPINA ESPECIAL!** +${propina}")
            elif propina >= 4:
                print(f"    💰 **Propina generosa** +${propina}")
            else:
                print(f"    💸 Propina +${propina}")
        
        return propina

# ====================================================================
# SISTEMA DE GESTIÓN DE INCIDENCIAS
# ====================================================================

class SistemaGestionIncidencias:
    def __init__(self):
        self.quejas_clientes = {}
        self.problemas_repartidores = {}
    
    def cargar_quejas_clientes(self, archivo='quejas_clientes.csv'):
        try:
            with open(archivo, mode='r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for fila in reader:
                    self.quejas_clientes[fila['ID_Queja']] = {
                        'ID_Pedido': fila['ID_Pedido'], 'Gravedad': fila['Gravedad'], 'Procesada': False,
                        'ID_Cliente': fila['ID_Cliente'], 'Tipo_Queja': fila['Tipo_Queja'], 'Descripcion': fila['Descripcion'], 'Fecha': fila['Fecha']
                    }
            print(f"✅ Cargadas {len(self.quejas_clientes)} quejas de clientes")
            return True
        except FileNotFoundError:
            print(f"⚠️  No se encontró el archivo {archivo}")
            return False
    
    def cargar_problemas_repartidores(self, archivo='problemas_repartidores.csv'):
        try:
            with open(archivo, mode='r', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for fila in reader:
                    self.problemas_repartidores[fila['ID_Problema']] = {
                        'ID_Repartidor': fila['ID_Repartidor'], 'Gravedad': fila['Gravedad'], 'Procesada': False,
                        'Tipo_Problema': fila['Tipo_Problema'], 'Descripcion': fila['Descripcion'], 
                        'Costo_Reparacion': float(fila['Costo_Reparacion']), 'Fecha': fila['Fecha']
                    }
            print(f"✅ Cargados {len(self.problemas_repartidores)} problemas de repartidores")
            return True
        except FileNotFoundError:
            print(f"⚠️  No se encontró el archivo {archivo}")
            return False
    
    def obtener_queja_por_pedido(self, pedido_id):
        for queja_id, queja_data in self.quejas_clientes.items():
            if queja_data['ID_Pedido'] == pedido_id and not queja_data['Procesada']:
                return queja_id, queja_data
        return None, None
    
    def obtener_problema_repartidor(self, repartidor_id):
        problemas = []
        for problema_id, problema_data in self.problemas_repartidores.items():
            if (problema_data['ID_Repartidor'] == repartidor_id and not problema_data['Procesada']):
                problemas.append((problema_id, problema_data))
        return problemas
    
    def procesar_incidencia_pedido(self, pedido_id, repartidor_id, pedidos, repartidores, finanzas_empresa):
        incidencias = 0
        
        # Verificar quejas del cliente
        queja_id, queja_data = self.obtener_queja_por_pedido(pedido_id)
        if queja_id:
            self._procesar_queja_cliente(queja_id, queja_data, pedido_id, pedidos, finanzas_empresa)
            incidencias += 1
        
        # Verificar problemas del repartidor
        problemas = self.obtener_problema_repartidor(repartidor_id)
        for problema_id, problema_data in problemas:
            self._procesar_problema_repartidor(problema_id, problema_data, repartidor_id, repartidores, finanzas_empresa)
            incidencias += 1
        
        return incidencias > 0
    
    def _procesar_queja_cliente(self, queja_id, queja_data, pedido_id, pedidos, finanzas_empresa):
        print(f"\n❌ **QUEJA DEL CLIENTE** - {queja_data['Tipo_Queja']}")
        
        costo = 0
        if queja_data['Gravedad'] == 'Alta':
            costo = pedidos[pedido_id]['Gasto'] * 1.5
            pedidos[pedido_id]['Cobrado'] = False
            print(f"    💸 Reembolso completo +${costo:.2f}")
        elif queja_data['Gravedad'] == 'Media':
            costo = pedidos[pedido_id]['Gasto'] * 0.7
            pedidos[pedido_id]['Cobrado'] = False
            print(f"    💸 Reembolso parcial +${costo:.2f}")
        else:
            costo = pedidos[pedido_id]['Gasto'] * 0.3
            print(f"    💸 Cupón compensación +${costo:.2f}")
        
        finanzas_empresa['gastos_quejas'] += costo
        queja_data['Procesada'] = True
    
    def _procesar_problema_repartidor(self, problema_id, problema_data, repartidor_id, repartidores, finanzas_empresa):
        print(f"\n🔧 **PROBLEMA REPARTIDOR** - {problema_data['Tipo_Problema']}")
        
        costo = problema_data['Costo_Reparacion']
        if costo > 0:
            print(f"    💸 Costo reparación +${costo:.2f}")
            finanzas_empresa['gastos_reparaciones'] += costo
        
        if problema_data['Gravedad'] == 'Alta':
            repartidores[repartidor_id]['pedidos_perdidos'] += 1
            repartidores[repartidor_id]['problemas_reportados'] += 1
        elif problema_data['Gravedad'] == 'Media':
            repartidores[repartidor_id]['problemas_reportados'] += 1
        
        problema_data['Procesada'] = True

# ====================================================================
# MODULO 1: ENRUTAMIENTO (DIJKSTRA)
# ====================================================================

class GrafoCiudad:
    def __init__(self, coords):
        self.adyacencia = defaultdict(list)
        self.coords = coords

    def generar_aristas(self, nodos_interes, radio_maximo=150):
        nodos = list(nodos_interes)
        for i in range(len(nodos)):
            for j in range(i + 1, len(nodos)):
                nodo1, nodo2 = nodos[i], nodos[j]
                if nodo1 not in self.coords or nodo2 not in self.coords: continue
                distancia = calcular_distancia(self.coords[nodo1], self.coords[nodo2])
                if distancia <= radio_maximo:
                    self.adyacencia[nodo1].append((nodo2, distancia))
                    self.adyacencia[nodo2].append((nodo1, distancia))

    def dijkstra(self, inicio, fin):
        min_heap = [(0, inicio)]
        distancias = {nodo: float('inf') for nodo in self.adyacencia}
        if inicio in distancias: distancias[inicio] = 0
        padres = {}
        visitados = set()
        
        while min_heap:
            distancia_actual, nodo_actual = heapq.heappop(min_heap)
            if nodo_actual in visitados: continue
            visitados.add(nodo_actual)

            if nodo_actual == fin: break
                
            for vecino, peso in self.adyacencia.get(nodo_actual, []):
                if vecino in visitados: continue
                distancia_nueva = distancia_actual + peso
                if distancia_nueva < distancias.get(vecino, float('inf')):
                    distancias[vecino] = distancia_nueva
                    padres[vecino] = nodo_actual
                    heapq.heappush(min_heap, (distancia_nueva, vecino))

        camino = []
        nodo = fin
        while nodo in padres:
            camino.append(nodo)
            nodo = padres[nodo]
        if camino:
            camino.append(inicio)
            camino.reverse()
        
        distancia_total = distancias.get(fin, float('inf'))
        return distancia_total if distancia_total != float('inf') else None, camino

# ====================================================================
# MODULO 2: ASIGNACIÓN Y OPTIMIZACIÓN DE SECUENCIA
# ====================================================================

def distribuir_pedidos_equitativamente(pedidos, repartidores):
    pedidos_por_asignar = list(pedidos.keys())
    random.shuffle(pedidos_por_asignar)
    repartidores_lista = list(repartidores.keys())
    num_repartidores = len(repartidores_lista)
    
    print(f"\n📦 DISTRIBUCIÓN DE PEDIDOS")
    
    for i, pedido_id in enumerate(pedidos_por_asignar):
        repartidor_idx = i % num_repartidores
        repartidor_id = repartidores_lista[repartidor_idx]
        
        pedidos[pedido_id]['Asignado_A'] = repartidor_id
        repartidores[repartidor_id]['carga_actual'] += 1
        repartidores[repartidor_id]['pedidos'].append(pedido_id)

def optimizar_secuencia_pedidos_greedy(rep_id, repartidores, pedidos, coords):
    pedidos_pendientes = repartidores[rep_id]['pedidos'].copy()
    secuencia_optima = []
    
    ubicacion_actual_nodo = repartidores[rep_id]['coord_nodo']

    while pedidos_pendientes:
        mejor_costo = float('inf')
        proximo_pedido_id = None
        ubicacion_actual_coord = coords.get(ubicacion_actual_nodo)

        for pedido_id in pedidos_pendientes:
            restaurante_nodo = pedidos[pedido_id]['Restaurante_ID']
            cliente_nodo = pedidos[pedido_id]['Cliente_Nodo']
            coord_restaurante = coords.get(restaurante_nodo)
            coord_cliente = coords.get(cliente_nodo)

            if not coord_restaurante or not coord_cliente or not ubicacion_actual_coord: continue

            dist_rep_a_rest = calcular_distancia(ubicacion_actual_coord, coord_restaurante)
            dist_rest_a_cli = calcular_distancia(coord_restaurante, coord_cliente)
            
            costo_total_viaje = dist_rep_a_rest + dist_rest_a_cli
            
            if costo_total_viaje < mejor_costo:
                mejor_costo = costo_total_viaje
                proximo_pedido_id = pedido_id
        
        if proximo_pedido_id:
            secuencia_optima.append(proximo_pedido_id)
            pedidos_pendientes.remove(proximo_pedido_id)
            ubicacion_actual_nodo = pedidos[proximo_pedido_id]['Cliente_Nodo']
        else:
            break

    repartidores[rep_id]['pedidos'] = secuencia_optima
    print(f"    🗺️  {rep_id}: {len(secuencia_optima)} pedidos optimizados")
    
    return secuencia_optima

def mostrar_resumen_pedidos(pedidos):
    print(f"\n📊 RESUMEN INICIAL")
    print(f"Total pedidos: {len(pedidos)}")
    
    por_restaurante = defaultdict(list)
    for pid, data in pedidos.items():
        por_restaurante[data['Nombre_Restaurante']].append(pid)
    
    for restaurante, pedidos_list in por_restaurante.items():
        total_gasto = sum(pedidos[pid]['Gasto'] for pid in pedidos_list)
        print(f"    🍽️  {restaurante}: {len(pedidos_list)} pedidos (${total_gasto:.2f})")

def mostrar_ruta_completa(pedido, rep_id, posicion_inicial, restaurante_nodo, cliente_nodo, coords):
    """Muestra la ruta completa con todos los detalles de ubicación"""
    # Obtener coordenadas para mostrar posiciones
    coord_inicio = coords.get(posicion_inicial, (0, 0))
    coord_rest = coords.get(restaurante_nodo, (0, 0))
    coord_cliente = coords.get(cliente_nodo, (0, 0))
    
    print(f"\n📍 **{rep_id}** entregando **{list(pedido.keys())[0]}**")
    print(f"    🗺️  RUTA: {posicion_inicial}({coord_inicio[0]},{coord_inicio[1]})")
    print(f"           ↘️  {pedido['Nombre_Restaurante']} ({restaurante_nodo})({coord_rest[0]},{coord_rest[1]})")
    print(f"           ↘️  {pedido['Nombre_Cliente']} - {pedido['Direccion']} ({cliente_nodo})({coord_cliente[0]},{coord_cliente[1]})")
    print(f"    👤 Cliente: {pedido['Nombre_Cliente']}")
    print(f"    🍽️  Restaurante: {pedido['Nombre_Restaurante']}")
    print(f"    💰 Valor: ${pedido['Gasto']:.2f} | 💳 {pedido['Metodo_Pago']}")

def simular_entrega_pedido(rep_id, pedido_id, pedidos, repartidores, mapa, sistema_incidencias, sistema_propinas, finanzas_empresa, coords):
    pedido = pedidos[pedido_id]
    
    # Mostrar ruta completa al inicio
    posicion_inicial = repartidores[rep_id]['coord_nodo']
    restaurante_nodo = pedido['Restaurante_ID']
    cliente_nodo = pedido['Cliente_Nodo']
    
    mostrar_ruta_completa(pedido, rep_id, posicion_inicial, restaurante_nodo, cliente_nodo, coords)
    
    # Verificar incidencias
    hubo_incidencia = sistema_incidencias.procesar_incidencia_pedido(
        pedido_id, rep_id, pedidos, repartidores, finanzas_empresa
    )
    
    # Simular ruta Repartidor -> Restaurante
    distancia_rest, camino_rest = mapa.dijkstra(posicion_inicial, restaurante_nodo)
    
    if distancia_rest:
        repartidores[rep_id]['distancia_recorrida'] += distancia_rest
        repartidores[rep_id]['coord_nodo'] = restaurante_nodo
        repartidores[rep_id]['coord_xy'] = mapa.coords[restaurante_nodo]
        print(f"    🛵 Hacia restaurante: {distancia_rest:.1f}u")
    else:
        print(f"    ❌ Error en ruta al restaurante")
        return False
    
    # Simular ruta Restaurante -> Cliente
    distancia_cli, camino_cli = mapa.dijkstra(restaurante_nodo, cliente_nodo)
    
    if distancia_cli:
        repartidores[rep_id]['distancia_recorrida'] += distancia_cli
        repartidores[rep_id]['coord_nodo'] = cliente_nodo
        repartidores[rep_id]['coord_xy'] = mapa.coords[cliente_nodo]
        repartidores[rep_id]['pedidos_entregados'] += 1
        print(f"    📦 Hacia cliente: {distancia_cli:.1f}u")
    else:
        print(f"    ❌ Error en ruta al cliente")
        return False
    
    # Procesar cobro y propinas
    pedidos[pedido_id]['Completado'] = True
    distancia_total = distancia_rest + distancia_cli
    
    print(f"    📏 **Distancia total:** {distancia_total:.1f}u")
    
    if pedidos[pedido_id].get('Cobrado', True):
        repartidores[rep_id]['ingresos_generados'] += pedido['Gasto']
        finanzas_empresa['ingresos_pedidos'] += pedido['Gasto']
        
        # Solo dar propina si no hubo incidencias
        if not hubo_incidencia:
            sistema_propinas.aplicar_propina(pedido_id, rep_id, pedidos, repartidores)
        else:
            print(f"    ❌ Sin propina por incidencia")
        
        print(f"    ✅ **ENTREGA EXITOSA** - Cobrado: ${pedido['Gasto']:.2f}")
    else:
        print(f"    💸 **PEDIDO REEMBOLSADO** - No cobrado")
    
    print(f"    {'='*50}")
    return True

def mostrar_metricas_finales(repartidores, pedidos, finanzas_empresa, sistema_incidencias):
    print("\n" + "="*70)
    print("📈 RESUMEN FINAL")
    print("="*70)
    
    total_pedidos = len(pedidos)
    pedidos_completados = sum(1 for p in pedidos.values() if p.get('Completado', False))
    pedidos_cobrados = sum(1 for p in pedidos.values() if p.get('Cobrado', False))
    propinas_totales = sum(p.get('Propina', 0) for p in pedidos.values())
    
    print(f"\n📊 EFICIENCIA")
    print(f"    • Pedidos completados: {pedidos_completados}/{total_pedidos}")
    print(f"    • Pedidos cobrados: {pedidos_cobrados}/{total_pedidos}")
    print(f"    • Propinas totales: ${propinas_totales:.2f}")
    
    print(f"\n🚴 REPARTIDORES")
    for rep_id, data in repartidores.items():
        print(f"    {rep_id}:")
        print(f"      • Entregas: {data.get('pedidos_entregados', 0)}")
        print(f"      • Ingresos: ${data.get('ingresos_generados', 0):.2f}")
        print(f"      • Propinas: ${data.get('propinas_totales', 0):.2f}")
        print(f"      • Distancia: {data.get('distancia_recorrida', 0):.1f}u")
    
    gastos_incidencias = finanzas_empresa.get('gastos_quejas', 0) + finanzas_empresa.get('gastos_reparaciones', 0)
    ingresos_totales = finanzas_empresa['ingresos_pedidos'] + propinas_totales
    balance_final = finanzas_empresa['capital_inicial'] + ingresos_totales - gastos_incidencias
    ganancia_perdida = balance_final - finanzas_empresa['capital_inicial']
    
    print(f"\n💰 FINANZAS")
    print(f"    • Capital inicial: ${finanzas_empresa['capital_inicial']:.2f}")
    print(f"    • Ingresos pedidos: ${finanzas_empresa['ingresos_pedidos']:.2f}")
    print(f"    • Ingresos propinas: ${propinas_totales:.2f}")
    print(f"    • Gastos incidencias: ${gastos_incidencias:.2f}")
    print(f"    • Balance final: ${balance_final:.2f}")
    
    if ganancia_perdida > 0: 
        print(f"    🎉 GANANCIA: +${ganancia_perdida:.2f}")
    elif ganancia_perdida < 0: 
        print(f"    💀 PÉRDIDA: ${ganancia_perdida:.2f}")
    else: 
        print(f"    ⚖️  EQUILIBRIO")

# ====================================================================
# SIMULACIÓN PRINCIPAL
# ====================================================================

def simular_logistica_multi_repartidor():
    print("="*70)
    print("🚀 SISTEMA DE DELIVERY - SIMULACIÓN")
    print("="*70)
    print("   💰 Capital: $3,000 | 🚴 3 repartidores")
    print("   📦 Sistema de propinas realista")
    print("="*70)
    
    sistema_incidencias = SistemaGestionIncidencias()
    sistema_propinas = SistemaPropinas()
    sistema_incidencias.cargar_quejas_clientes()
    sistema_incidencias.cargar_problemas_repartidores()
    
    finanzas_empresa = {
        'capital_inicial': 3000.00,
        'ingresos_pedidos': 0.00,
        'gastos_quejas': 0.00,
        'gastos_reparaciones': 0.00
    }
    
    # Carga de datos
    coords, tipos = leer_coordenadas()
    pedidos = leer_pedidos()
    if not coords or not pedidos: return

    BASE_NODE = 'B01'
    NUM_REPARTIDORES = 3
    repartidores = generar_repartidores(NUM_REPARTIDORES, BASE_NODE, coords)
    
    # Crear mapa
    mapa = GrafoCiudad(coords)
    mapa.generar_aristas(coords.keys(), radio_maximo=100)

    # Distribución y optimización
    distribuir_pedidos_equitativamente(pedidos, repartidores)
    mostrar_resumen_pedidos(pedidos)
    
    print(f"\n🗺️ OPTIMIZANDO RUTAS")
    for rep_id in repartidores:
        if repartidores[rep_id]['pedidos']:
            optimizar_secuencia_pedidos_greedy(rep_id, repartidores, pedidos, coords)

    # Simulación de entregas
    print(f"\n" + "="*70)
    print("🚚 INICIANDO ENTREGAS")
    print("="*70)
    
    for rep_id in repartidores:
        pedidos_rep = repartidores[rep_id]['pedidos']
        if pedidos_rep:
            print(f"\n🎯 {rep_id} - {len(pedidos_rep)} pedidos")
            for pedido_id in pedidos_rep:
                simular_entrega_pedido(rep_id, pedido_id, pedidos, repartidores, mapa, sistema_incidencias, sistema_propinas, finanzas_empresa, coords)

    # Métricas finales
    mostrar_metricas_finales(repartidores, pedidos, finanzas_empresa, sistema_incidencias)
    
    print("\n" + "="*70)
    print("🏁 SIMULACIÓN COMPLETADA")
    print("="*70)

if __name__ == "__main__":
    simular_logistica_multi_repartidor()