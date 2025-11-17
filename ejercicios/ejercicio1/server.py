from visualizacion import create_server

def main():
    server = create_server(grid_w=12, grid_h=12, window_px=600, num_suciedad=16, num_obstaculos=18)
    server.port = 8525
    print("Abrir en el navegador: http://127.0.0.1:8521")
    server.launch()

if __name__ == "__main__":
    main()
