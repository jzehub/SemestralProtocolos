import requests
import json
import urllib3
from requests.auth import HTTPBasicAuth
from datetime import datetime

# Deshabilita advertencias de SSL
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Configuracion de conexion al router
ip_router = "192.168.122.2"
credenciales = HTTPBasicAuth("admin", "Protocolos321")
encabezados = {
    "Accept": "application/yang-data+json",
    "Content-Type": "application/yang-data+json"
}
url_base_datos = f"https://{ip_router}/restconf/data"
url_base_operaciones = f"https://{ip_router}/restconf/operations"
modulo_native = "Cisco-IOS-XE-native"

def aplicar_configuracion(uri: str, payload: dict):
    """Aplica configuracion usando metodo PUT"""
    try:
        respuesta = requests.put(url_base_datos + uri,
                                 auth=credenciales, headers=encabezados,
                                 json=payload, verify=False, timeout=30)
        print(f"PUT  {uri} -> {respuesta.status_code}")
        if respuesta.status_code not in (200, 201, 204):
            print("  ERROR:", respuesta.text)
            return False
        return True
    except Exception as e:
        print(f"  EXCEPCION: {e}")
        return False

def obtener_y_guardar(uri: str, nombre_archivo: str):
    """Obtiene datos del router y los guarda en archivo JSON"""
    respuesta = requests.get(url_base_datos + uri,
                             auth=credenciales, headers=encabezados,
                             verify=False)
    print(f"GET  {uri} -> {respuesta.status_code}")
    if respuesta.status_code == 200:
        with open(nombre_archivo, "w") as archivo:
            json.dump(respuesta.json(), archivo, indent=2)
        print("  Guardado:", nombre_archivo)
        return True
    else:
        print("  No hay datos o el endpoint no existe.")
        return False

def ejecutar_comando(endpoint: str, payload: dict, nombre_archivo: str = None):
    """Ejecuta comandos operativos en el router (show, ping, traceroute, etc.)"""
    respuesta = requests.post(url_base_operaciones + endpoint,
                              auth=credenciales, headers=encabezados,
                              json=payload, verify=False)
    print(f"POST {endpoint} -> {respuesta.status_code}")
    if respuesta.status_code == 200:
        datos = respuesta.json()
        if nombre_archivo:
            with open(nombre_archivo, "w") as archivo:
                json.dump(datos, archivo, indent=2)
            print("  Guardado:", nombre_archivo)
        return True
    else:
        print("  ERROR:", respuesta.text)
        return False

def configurar_eigrp_ipv6():
    """Configura solo EIGRP IPv6 named-mode segun modelo YANG"""
    uri = f"/{modulo_native}:native/router/Cisco-IOS-XE-eigrp:router-eigrp"
    payload = {
        "Cisco-IOS-XE-eigrp:router-eigrp": {
            "eigrp": {
                "named-mode": [
                    {
                        "name": "ZONA1",
                        "address-family": {
                            "ipv6": {
                                "af-ipv6": [
                                    {
                                        "unicast": "unicast",
                                        "autonomous-system": 100,
                                        #"router-id": "1.1.1.1",
                                        "topology": {
                                            "topo-base": [
                                                {
                                                    "topology-base": "base"
                                                }
                                            ]
                                        }
                                    }
                                ]
                            }
                        }
                    }
                ]
            }
        }
    }
    return aplicar_configuracion(uri, payload)

def generar_encabezado():
    """Genera encabezado con timestamp para archivos de salida"""
    return f"Generado el {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"

def guardar_config_eigrp(archivo_json: str, archivo_txt: str):
    """Convierte configuracion EIGRP de JSON a formato texto legible"""
    try:
        with open(archivo_json, "r") as f:
            datos = json.load(f)
            eigrp_data = datos["Cisco-IOS-XE-eigrp:router-eigrp"]["eigrp"]
            
            with open(archivo_txt, "w") as out:
                out.write(generar_encabezado())
                out.write("===== CONFIGURACION EIGRP =====\n\n")
                
                # Procesa named-mode
                if "named-mode" in eigrp_data:
                    out.write("--- EIGRP NAMED-MODE ---\n")
                    for instancia in eigrp_data["named-mode"]:
                        out.write(f"Nombre de instancia: {instancia['name']}\n")
                        if "address-family" in instancia and "ipv6" in instancia["address-family"]:
                            af = instancia["address-family"]["ipv6"]["af-ipv6"][0]
                            out.write(f"  Protocolo: IPv6 {af['unicast']}\n")
                            out.write(f"  Sistema Autónomo: {af['autonomous-system']}\n")
                            topo = af["topology"]["topo-base"][0]["topology-base"]
                            out.write(f"  Topologia: {topo}\n")
                        out.write("\n")
                else:
                    out.write("No hay configuracion EIGRP named-mode.\n")
                    
    except Exception as e:
        print(f"Error al guardar configuracion EIGRP: {e}")

def guardar_interfaces_ipv6(archivo_json: str, archivo_txt: str):
    """Convierte estado de interfaces IPv6 de JSON a formato texto legible"""
    try:
        with open(archivo_json, "r") as f:
            datos = json.load(f)
            interfaces = datos["ietf-interfaces:interfaces-state"]["interface"]
            
            with open(archivo_txt, "w") as out:
                out.write(generar_encabezado())
                out.write("===== INTERFACES CON IPv6 =====\n")
                
                interfaces_ipv6 = []
                for intf in interfaces:
                    # Busca interfaces que tengan IPv6 habilitado
                    if any("ipv6" in str(intf).lower() for key in intf.keys()):
                        interfaces_ipv6.append(intf)
                    elif intf['name'].startswith(('GigabitEthernet', 'FastEthernet', 'Ethernet')):
                        interfaces_ipv6.append(intf)
                
                if interfaces_ipv6:
                    for intf in interfaces_ipv6:
                        out.write(f"Interfaz: {intf['name']}\n")
                        out.write(f"  Estado operativo: {intf['oper-status']}\n")
                        out.write(f"  Estado administrativo: {intf.get('admin-status', 'N/A')}\n")
                        if "phys-address" in intf:
                            out.write(f"  MAC: {intf['phys-address']}\n")
                        out.write("  --------------------\n")
                else:
                    out.write("No se encontraron interfaces con IPv6.\n")
                    
    except Exception as e:
        print(f"Error al guardar interfaces IPv6: {e}")

def guardar_rutas_eigrp_ipv6(archivo_json: str, archivo_txt: str):
    """Convierte rutas EIGRP IPv6 de JSON a formato texto legible"""
    try:
        with open(archivo_json, "r") as f:
            datos = json.load(f)
            with open(archivo_txt, "w") as out:
                out.write(generar_encabezado())
                out.write("===== TABLA DE RUTAS EIGRP IPv6 =====\n")
                
                # Busca estructura de datos EIGRP
                eigrp_data = None
                if "Cisco-IOS-XE-eigrp-oper:eigrp-oper-data" in datos:
                    eigrp_data = datos["Cisco-IOS-XE-eigrp-oper:eigrp-oper-data"]
                elif "eigrp-oper-data" in datos:
                    eigrp_data = datos["eigrp-oper-data"]
                
                if not eigrp_data:
                    out.write("No se encontraron datos operativos de EIGRP IPv6.\n")
                    return
                
                instancias_ipv6 = 0
                # Procesa solo instancias EIGRP IPv6
                for instancia in eigrp_data.get("eigrp-instance", []):
                    afi = instancia.get("afi")
                    
                    # Filtra solo IPv6 (AFI = 2 o "eigrp-af-ipv6")
                    if afi == "eigrp-af-ipv6" or afi == 2:
                        instancias_ipv6 += 1
                        out.write(f"=== INSTANCIA EIGRP IPv6 #{instancias_ipv6} ===\n")
                        out.write(f"VRF: {instancia.get('vrf-name', 'default')}\n")
                        out.write(f"Sistema Autonomo: {instancia.get('as-num', 'N/A')}\n")
                        out.write(f"Router-ID: {instancia.get('router-id', 'No configurado')}\n")
                        
                        if instancia.get('name'):
                            out.write(f"Nombre: {instancia['name']}\n")
                        
                        # Informacion de vecinos
                        vecinos = instancia.get("eigrp-neighbor", [])
                        out.write(f"Vecinos IPv6: {len(vecinos)}\n")
                        
                        out.write("\n--- TOPOLOGIAS ---\n")
                        
                        # Procesa topologias y rutas IPv6
                        for topo in instancia.get("eigrp-topo", []):
                            topo_id = topo.get("topo-id", 0)
                            out.write(f"Topologia {topo_id}:\n")
                            
                            redes_ipv6 = 0
                            for red in topo.get("eigrp-network", []):
                                afi_red = red.get("afi")
                                
                                # Solo procesa redes IPv6
                                if afi_red == "eigrp-af-ipv6" or afi_red == 2:
                                    redes_ipv6 += 1
                                    prefijo = red.get("ip-prefix", "N/A")
                                    out.write(f"  Red IPv6: {prefijo}\n")
                                    out.write(f"    Distancia Factible: {red.get('fd-metric', 'N/A')}\n")
                                    out.write(f"    Distancia Reportada: {red.get('rd-metric', 'N/A')}\n")
                                    out.write(f"    Sucesores: {red.get('successor-count', 0)}\n")
                                    out.write(f"    Estado: {'Activa' if red.get('active') else 'Pasiva'}\n")
                                    
                                    # Rutas individuales
                                    rutas = red.get("eigrp-route", [])
                                    for idx, ruta in enumerate(rutas, 1):
                                        out.write(f"    Ruta {idx}:\n")
                                        out.write(f"      Next-hop: {ruta.get('nexthop', 'N/A')}\n")
                                        out.write(f"      Interfaz: {ruta.get('originating-interface', 'N/A')}\n")
                                        out.write(f"      Metrica: {ruta.get('metric', 'N/A')}\n")
                                        out.write(f"      En tabla RIB: {'Si' if ruta.get('in-rib') else 'No'}\n")
                                    
                                    out.write("    ----------\n")
                            
                            if redes_ipv6 == 0:
                                out.write("  No hay redes IPv6 en esta topologia.\n")
                        
                        out.write("==========================================\n\n")
                
                if instancias_ipv6 == 0:
                    out.write("No se encontraron instancias EIGRP IPv6 activas.\n")
                    out.write("Verifique que EIGRP IPv6 este configurado y funcionando.\n")
                    
    except Exception as e:
        print(f"Error al procesar rutas EIGRP IPv6: {e}")
        # Guardar archivo debug para analisis
        try:
            with open("debug_eigrp_ipv6.json", "w") as debug_file:
                json.dump(datos, debug_file, indent=2)
            print("Archivo de debug guardado: debug_eigrp_ipv6.json")
        except:
            pass

if __name__ == "__main__":
    print("\n=== CONFIGURACIN EIGRP IPv6 UNICAMENTE ===")
    
    print("\n1. Configurando EIGRP IPv6 named-mode...")
    if configurar_eigrp_ipv6():
        print("    EIGRP IPv6 configurado exitosamente")
    else:
        print("    Error configurando EIGRP IPv6")

    print("\n2. Guardando configuracion EIGRP...")
    if obtener_y_guardar("/Cisco-IOS-XE-native:native/router/Cisco-IOS-XE-eigrp:router-eigrp", "eigrp_ipv6_config.json"):
        print("    Configuracion guardada exitosamente")
    else:
        print("    No se pudo obtener la configuracion")

    print("\n3. Obteniendo estado operativo EIGRP IPv6...")
    eigrp_ok = obtener_y_guardar("/Cisco-IOS-XE-eigrp-oper:eigrp-oper-data", "eigrp_ipv6_operativo.json")
    
    if not eigrp_ok:
        print("   Intentando endpoint alternativo...")
        eigrp_ok = obtener_y_guardar("/Cisco-IOS-XE-eigrp:eigrp-oper-data", "eigrp_ipv6_operativo.json")

    print("\n4. Obteniendo estado de interfaces...")
    obtener_y_guardar("/ietf-interfaces:interfaces-state", "interfaces_estado.json")

    print("\n5. Generando reportes...")
    import os
    if os.path.exists("eigrp_ipv6_config.json"):
        guardar_config_eigrp("eigrp_ipv6_config.json", "configuracion_eigrp_ipv6.txt")
        print("   Reporte de configuracion generado")
    
    guardar_interfaces_ipv6("interfaces_estado.json", "interfaces_ipv6.txt")
    print("    Reporte de interfaces generado")
    
    # Genera reporte de rutas solo si hay datos operativos
    if os.path.exists("eigrp_ipv6_operativo.json"):
        guardar_rutas_eigrp_ipv6("eigrp_ipv6_operativo.json", "tabla_rutas_eigrp_ipv6.txt")
        print("    Tabla de rutas generada")
    else:
        print("   ! Sin datos operativos EIGRP - omitiendo tabla de rutas")
        
    print("\n=== CONFIGURACION IPv6 COMPLETADA ===")
    print("\nArchivos generados:")
    print("- eigrp_ipv6_config.json (configuracion JSON)")
    print("- configuracion_eigrp_ipv6.txt (configuracion legible)")
    print("- interfaces_ipv6.txt (estado de interfaces)")
    if os.path.exists("eigrp_ipv6_operativo.json"):
        print("- tabla_rutas_eigrp_ipv6.txt (rutas EIGRP IPv6)") 