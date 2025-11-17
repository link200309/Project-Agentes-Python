# run2.py
import socket
import sys
from visualizacion import create_server

def puerto_libre(inicio=8521, fin=8550, host="127.0.0.1"):
    for p in range(inicio, fin + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, p))
                return p
            except OSError:
                continue
    return None

def main():
    puerto = puerto_libre(8521, 8550)
    if puerto is None:
        print("No se encontró puerto libre entre 8521 y 8550. Cierra otras instancias o ajusta el rango.")
        sys.exit(1)

    server = create_server(grid_w=12, grid_h=12, window_px=600, num_comida=12, num_obstaculos=12)
    server.port = puerto
    url = f"http://127.0.0.1:{puerto}"
    print(f"Abrir en el navegador: {url}")
    try:
        server.launch()
    except Exception as e:
        print("Error al lanzar el servidor:", e)

if __name__ == "__main__":
    main()
