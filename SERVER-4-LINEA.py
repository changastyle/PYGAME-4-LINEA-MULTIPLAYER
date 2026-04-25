import socket
import threading
import json
import sys
import time

HOST = "0.0.0.0"
PORT = 65432

def get_local_ip():
    """Obtiene la IP local del servidor para compartir con clientes"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

ROW_COUNT = 6
COLUMN_COUNT = 7

class GameServer:
    def __init__(self):
        self.board = [[0 for _ in range(COLUMN_COUNT)] for _ in range(ROW_COUNT)]
        self.turn = 0
        self.players = {}  # conn -> player_id (0 or 1)
        self.lock = threading.RLock()
        self.game_over = False
        self.winner = None
        self.client_count = 0
        self.running = True
        self.server_socket = None
        
    def create_board(self):
        return [[0 for _ in range(COLUMN_COUNT)] for _ in range(ROW_COUNT)]
    
    def is_valid_location(self, col):
        return self.board[ROW_COUNT - 1][col] == 0
    
    def get_next_open_row(self, col):
        for r in range(ROW_COUNT):
            if self.board[r][col] == 0:
                return r
        return None
    
    def drop_piece(self, row, col, piece):
        self.board[row][col] = piece
        
    def winning_move(self, piece):
        # Horizontal
        for c in range(COLUMN_COUNT - 3):
            for r in range(ROW_COUNT):
                if (self.board[r][c] == piece and 
                    self.board[r][c+1] == piece and 
                    self.board[r][c+2] == piece and 
                    self.board[r][c+3] == piece):
                    return True
                    
        # Vertical
        for c in range(COLUMN_COUNT):
            for r in range(ROW_COUNT - 3):
                if (self.board[r][c] == piece and 
                    self.board[r+1][c] == piece and 
                    self.board[r+2][c] == piece and 
                    self.board[r+3][c] == piece):
                    return True
                    
        # Diagonal ascendente
        for c in range(COLUMN_COUNT - 3):
            for r in range(ROW_COUNT - 3):
                if (self.board[r][c] == piece and 
                    self.board[r+1][c+1] == piece and 
                    self.board[r+2][c+2] == piece and 
                    self.board[r+3][c+3] == piece):
                    return True
                    
        # Diagonal descendente
        for c in range(COLUMN_COUNT - 3):
            for r in range(3, ROW_COUNT):
                if (self.board[r][c] == piece and 
                    self.board[r-1][c+1] == piece and 
                    self.board[r-2][c+2] == piece and 
                    self.board[r-3][c+3] == piece):
                    return True
                    
        return False
    
    def is_board_full(self):
        for c in range(COLUMN_COUNT):
            if self.board[ROW_COUNT - 1][c] == 0:
                return False
        return True
    
    def reset_game(self):
        with self.lock:
            self.board = self.create_board()
            self.turn = 0
            self.game_over = False
            self.winner = None
    
    def send_message(self, conn, msg):
        try:
            data = json.dumps(msg).encode() + b"\n"
            conn.sendall(data)
        except:
            pass
    
    def broadcast(self, msg):
        with self.lock:
            connections = list(self.players.keys())
        
        msg_type = msg.get("type", "unknown")
        print(f"Broadcasting {msg_type} a {len(connections)} jugadores")
        
        for conn in connections:
            self.send_message(conn, msg)
    
    def send_state(self, conn):
        with self.lock:
            player_id = self.players.get(conn, 0)
            num_players = self.client_count
            board_copy = [row[:] for row in self.board]
            turn = self.turn
            game_over = self.game_over
            winner = self.winner
        
        is_my_turn = (player_id == turn and not game_over and num_players == 2)
        
        if game_over:
            status = "win" if winner is not None else "draw"
        elif num_players < 2:
            status = "waiting"
        else:
            status = "playing"
        
        self.send_message(conn, {
            "type": "state",
            "board": board_copy,
            "turn": turn,
            "player": player_id,
            "is_my_turn": is_my_turn,
            "status": status,
            "winner": winner,
            "game_over": game_over
        })
    
    def broadcast_state(self):
        with self.lock:
            connections = list(self.players.keys())
        
        for conn in connections:
            self.send_state(conn)
    
    def handle_client(self, conn, addr):
        try:
            with self.lock:
                if self.client_count >= 2:
                    self.send_message(conn, {
                        "type": "error",
                        "message": "Servidor lleno (máximo 2 jugadores)"
                    })
                    conn.close()
                    return
                    
                player_id = self.client_count
                self.client_count += 1
                self.players[conn] = player_id
                
            print(f"Jugador {player_id + 1} conectado desde {addr}")
            
            # Enviar mensaje de bienvenida
            self.send_message(conn, {
                "type": "connected",
                "player": player_id,
                "message": f"Eres el Jugador {player_id + 1}"
            })
            
            # Enviar estado actual al jugador recien conectado
            with self.lock:
                num_players = self.client_count
                print(f"Jugadores conectados: {num_players}/2")
                
                # Si ya hay 2 jugadores, iniciar juego ANTES de enviar estado
                if self.client_count == 2:
                    self.reset_game()
                    print("Dos jugadores conectados. Iniciando partida...")
            
            self.send_state(conn)
            
            # Si hay 2 jugadores, enviar mensajes de inicio a ambos
            with self.lock:
                if self.client_count == 2:
                    self.broadcast({
                        "type": "start",
                        "message": "Partida iniciada"
                    })
                    self.broadcast_state()
                    print("Mensajes de inicio enviados a ambos jugadores")
                    
            # Loop de recepción de mensajes
            buffer = b""
            while self.running:
                try:
                    data = conn.recv(1024)
                    if not data:
                        break
                except:
                    break
                    
                buffer += data
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    try:
                        msg = json.loads(line.decode())
                        self.handle_message(conn, msg)
                    except json.JSONDecodeError:
                        pass
                        
        except Exception as e:
            print(f"Error con cliente {addr}: {e}")
        finally:
            with self.lock:
                player_id = self.players.pop(conn, -1)
                if player_id != -1:
                    self.client_count -= 1
            self.broadcast({
                "type": "player_disconnected",
                "player": player_id,
                "message": f"Jugador {player_id + 1} se desconectó"
            })
            try:
                conn.close()
            except:
                pass
            print(f"Cliente {addr} desconectado")
    
    def handle_message(self, conn, msg):
        msg_type = msg.get("type")
        
        if msg_type == "move":
            col = msg.get("column")
            
            with self.lock:
                player_id = self.players.get(conn)
                if player_id is None:
                    self.send_message(conn, {
                        "type": "error",
                        "message": "No estás registrado"
                    })
                    return
                    
                if self.game_over:
                    self.send_message(conn, {
                        "type": "error",
                        "message": "El juego ha terminado"
                    })
                    return
                    
                if player_id != self.turn:
                    self.send_message(conn, {
                        "type": "error",
                        "message": "No es tu turno"
                    })
                    return
                    
                if col is None or not (0 <= col < COLUMN_COUNT):
                    self.send_message(conn, {
                        "type": "error",
                        "message": "Columna inválida"
                    })
                    return
                    
                if not self.is_valid_location(col):
                    self.send_message(conn, {
                        "type": "error",
                        "message": "Columna llena"
                    })
                    return
                
                row = self.get_next_open_row(col)
                piece = player_id + 1
                self.drop_piece(row, col, piece)
                
                if self.winning_move(piece):
                    self.game_over = True
                    self.winner = player_id
                    print(f"¡Jugador {player_id + 1} gana!")
                elif self.is_board_full():
                    self.game_over = True
                    self.winner = None
                    print("Empate!")
                else:
                    self.turn = 1 - self.turn
                    
            self.broadcast_state()
            
        elif msg_type == "reset":
            with self.lock:
                if self.client_count == 2:
                    self.reset_game()
            self.broadcast({
                "type": "start",
                "message": "Nueva partida iniciada"
            })
            self.broadcast_state()
    
    def stop(self):
        """Detiene el servidor"""
        print("\nDeteniendo servidor...")
        self.running = False
        if self.server_socket:
            try:
                self.server_socket.close()
            except:
                pass
        # Cerrar todas las conexiones de clientes
        with self.lock:
            for conn in list(self.players.keys()):
                try:
                    conn.close()
                except:
                    pass
    
    def start(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((HOST, PORT))
        self.server_socket.listen()
        self.server_socket.settimeout(1.0)  # Timeout para poder verificar running
        
        local_ip = get_local_ip()
        print(f"=== SERVIDOR CUATRO EN LINEA ===")
        print(f"Servidor iniciado en {HOST}:{PORT}")
        print(f"IP local para compartir: {local_ip}")
        print(f"Puerto: {PORT}")
        print("Esperando jugadores...")
        print("Presiona 'q' + Enter para detener el servidor")
        print("=" * 32)
        
        # Thread para leer input del usuario
        def input_thread():
            while self.running:
                try:
                    cmd = input().strip().lower()
                    if cmd == 'q':
                        self.stop()
                        break
                except EOFError:
                    break
        
        input_t = threading.Thread(target=input_thread, daemon=True)
        input_t.start()
        
        try:
            while self.running:
                try:
                    conn, addr = self.server_socket.accept()
                    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                    print(f"Nueva conexion desde {addr}")
                    thread = threading.Thread(target=self.handle_client, args=(conn, addr))
                    thread.daemon = True
                    thread.start()
                except socket.timeout:
                    continue
                except:
                    if self.running:
                        print("Error al aceptar conexión")
                    break
        finally:
            self.stop()

if __name__ == "__main__":
    server = GameServer()
    try:
        server.start()
    except KeyboardInterrupt:
        server.stop()
    print("Servidor detenido")
    sys.exit(0)
