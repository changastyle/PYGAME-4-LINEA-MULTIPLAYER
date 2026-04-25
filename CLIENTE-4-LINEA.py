import pygame
import sys
import math
import socket
import threading
import json
import tkinter as tk
from tkinter import simpledialog, messagebox

# Constantes del juego
BLUE = (0, 0, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
GREEN = (0, 255, 0)

ROW_COUNT = 6
COLUMN_COUNT = 7

SQUARESIZE = 100
RADIUS = int(SQUARESIZE / 2 - 5)

width = COLUMN_COUNT * SQUARESIZE
height = (ROW_COUNT + 1) * SQUARESIZE
size = (width, height)

DEFAULT_PORT = 65432

class NetworkClient:
    """Cliente de red para modo multijugador online"""
    def __init__(self):
        self.socket = None
        self.connected = False
        self.player_id = None
        self.board = None
        self.turn = 0
        self.is_my_turn = False
        self.game_over = False
        self.winner = None
        self.status = "connecting"
        self.lock = threading.Lock()
        self.receive_thread = None
        self.buffer = b""
        
    def connect(self, host, port=DEFAULT_PORT):
        """Conecta al servidor"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            self.socket.settimeout(5)
            self.socket.connect((host, port))
            self.socket.settimeout(None)
            self.connected = True
            self.receive_thread = threading.Thread(target=self.receive_loop)
            self.receive_thread.daemon = True
            self.receive_thread.start()
            print(f"[CLIENTE] Conectado a {host}:{port}")
            return True
        except Exception as e:
            print(f"Error de conexion: {e}")
            return False
            
    def disconnect(self):
        """Desconecta del servidor"""
        self.connected = False
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
            self.socket = None
            
    def send(self, msg):
        """Envia un mensaje al servidor"""
        if self.socket and self.connected:
            try:
                data = json.dumps(msg).encode() + b"\n"
                self.socket.sendall(data)
                return True
            except:
                self.connected = False
                return False
        return False
        
    def send_move(self, column):
        """Envia un movimiento al servidor"""
        return self.send({"type": "move", "column": column})
        
    def receive_loop(self):
        """Loop de recepcion de mensajes"""
        while self.connected:
            try:
                data = self.socket.recv(4096)
                if not data:
                    self.connected = False
                    break
                self.buffer += data
                while b"\n" in self.buffer:
                    line, self.buffer = self.buffer.split(b"\n", 1)
                    self.handle_message(line.decode())
            except Exception as e:
                if self.connected:
                    print(f"Error en recepcion: {e}")
                self.connected = False
                break
                
    def handle_message(self, data):
        """Procesa un mensaje recibido"""
        try:
            msg = json.loads(data)
            msg_type = msg.get("type")
            print(f"[CLIENTE] Recibido: {msg_type} - {msg}")
            
            with self.lock:
                if msg_type == "connected":
                    self.player_id = msg.get("player")
                    self.status = "waiting"
                    print(f"[CLIENTE] Conectado como Jugador {self.player_id + 1}")
                    
                elif msg_type == "start":
                    self.status = "playing"
                    print(f"[CLIENTE] Partida iniciada!")
                    
                elif msg_type == "state":
                    self.board = msg.get("board")
                    self.turn = msg.get("turn")
                    self.is_my_turn = msg.get("is_my_turn")
                    self.game_over = msg.get("game_over")
                    self.winner = msg.get("winner")
                    self.status = msg.get("status")
                    print(f"[CLIENTE] Estado actualizado - status: {self.status}, turno: {self.turn}, mi_turno: {self.is_my_turn}")
                    
                elif msg_type == "error":
                    print(f"[CLIENTE] Error del servidor: {msg.get('message')}")
                    
                elif msg_type == "player_disconnected":
                    self.status = "disconnected"
                    print(f"[CLIENTE] Jugador desconectado")
                    
        except json.JSONDecodeError:
            print(f"[CLIENTE] Error decodificando: {data}")
            
    def get_state(self):
        """Obtiene el estado actual del juego"""
        with self.lock:
            return {
                "board": self.board,
                "turn": self.turn,
                "is_my_turn": self.is_my_turn,
                "game_over": self.game_over,
                "winner": self.winner,
                "status": self.status,
                "player_id": self.player_id,
                "connected": self.connected
            }


class ConnectFour:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode(size)
        self.big_font = pygame.font.SysFont("monospace", 75)
        self.small_font = pygame.font.SysFont("monospace", 35)
        self.tiny_font = pygame.font.SysFont("monospace", 25)
        self.mode = None  # "local" o "online"
        self.network = None
        self.reset_game()
        
    def reset_game(self):
        """Reinicia el juego"""
        self.board = self.create_board()
        self.game_over = False
        self.turn = 0
        self.winner = None
        
    def create_board(self):
        """Crea un tablero vacio"""
        return [[0 for _ in range(COLUMN_COUNT)] for _ in range(ROW_COUNT)]
    
    def drop_piece(self, board, row, col, piece):
        """Coloca una ficha en el tablero"""
        board[row][col] = piece
        
    def is_valid_location(self, board, col):
        """Verifica si una columna es valida"""
        return 0 <= col < COLUMN_COUNT and board[ROW_COUNT - 1][col] == 0
    
    def get_next_open_row(self, board, col):
        """Encuentra la siguiente fila disponible"""
        for r in range(ROW_COUNT):
            if board[r][col] == 0:
                return r
        return None
                
    def winning_move(self, board, piece):
        """Verifica si hay una victoria"""
        # Horizontal
        for c in range(COLUMN_COUNT - 3):
            for r in range(ROW_COUNT):
                if (board[r][c] == piece and board[r][c+1] == piece and 
                    board[r][c+2] == piece and board[r][c+3] == piece):
                    return True
                    
        # Vertical
        for c in range(COLUMN_COUNT):
            for r in range(ROW_COUNT - 3):
                if (board[r][c] == piece and board[r+1][c] == piece and 
                    board[r+2][c] == piece and board[r+3][c] == piece):
                    return True
                    
        # Diagonal ascendente
        for c in range(COLUMN_COUNT - 3):
            for r in range(ROW_COUNT - 3):
                if (board[r][c] == piece and board[r+1][c+1] == piece and 
                    board[r+2][c+2] == piece and board[r+3][c+3] == piece):
                    return True
                    
        # Diagonal descendente
        for c in range(COLUMN_COUNT - 3):
            for r in range(3, ROW_COUNT):
                if (board[r][c] == piece and board[r-1][c+1] == piece and 
                    board[r-2][c+2] == piece and board[r-3][c+3] == piece):
                    return True
                    
        return False
    
    def is_board_full(self, board):
        """Verifica si el tablero esta lleno"""
        for c in range(COLUMN_COUNT):
            if board[ROW_COUNT - 1][c] == 0:
                return False
        return True
    
    def draw_board(self, board):
        """Dibuja el tablero"""
        for c in range(COLUMN_COUNT):
            for r in range(ROW_COUNT):
                pygame.draw.rect(self.screen, BLUE,
                               (c * SQUARESIZE, r * SQUARESIZE + SQUARESIZE, SQUARESIZE, SQUARESIZE))
                pygame.draw.circle(self.screen, BLACK,
                                 (int(c * SQUARESIZE + SQUARESIZE / 2),
                                  int(r * SQUARESIZE + SQUARESIZE + SQUARESIZE / 2)), RADIUS)
                
        for c in range(COLUMN_COUNT):
            for r in range(ROW_COUNT):
                if board[r][c] == 1:
                    pygame.draw.circle(self.screen, RED,
                                     (int(c * SQUARESIZE + SQUARESIZE / 2),
                                      height - int(r * SQUARESIZE + SQUARESIZE / 2)), RADIUS)
                elif board[r][c] == 2:
                    pygame.draw.circle(self.screen, YELLOW,
                                     (int(c * SQUARESIZE + SQUARESIZE / 2),
                                      height - int(r * SQUARESIZE + SQUARESIZE / 2)), RADIUS)
                    
    def draw_menu(self):
        """Dibuja el menu principal"""
        self.screen.fill(BLACK)
        
        title = self.big_font.render("CUATRO EN LINEA", True, BLUE)
        self.screen.blit(title, (width//2 - title.get_width()//2, 50))
        
        # Boton Local
        pygame.draw.rect(self.screen, GREEN, (150, 200, 400, 80))
        local_text = self.small_font.render("1. Juego Local", True, BLACK)
        self.screen.blit(local_text, (width//2 - local_text.get_width()//2, 220))
        
        # Boton Online
        pygame.draw.rect(self.screen, YELLOW, (150, 320, 400, 80))
        online_text = self.small_font.render("2. Multijugador Online", True, BLACK)
        self.screen.blit(online_text, (width//2 - online_text.get_width()//2, 340))
        
        # Instrucciones
        instr = self.tiny_font.render("Haz clic en una opcion", True, WHITE)
        self.screen.blit(instr, (width//2 - instr.get_width()//2, 450))
        
        pygame.display.update()
        
    def get_server_address(self):
        """Pide la direccion del servidor mediante un dialogo"""
        root = tk.Tk()
        root.withdraw()
        
        server = simpledialog.askstring("Conectar al servidor",
                                       "Introduce la IP del servidor (ej: 192.168.1.100):\nDeja en blanco para localhost",
                                       initialvalue="localhost")
        root.destroy()
        
        if server is None:
            return None
        if server.strip() == "":
            server = "localhost"
        return server
        
    def show_connection_status(self, message, color=WHITE):
        """Muestra el estado de conexion"""
        self.screen.fill(BLACK)
        text = self.small_font.render(message, True, color)
        self.screen.blit(text, (width//2 - text.get_width()//2, height//2 - 50))
        
        if self.network and self.network.player_id is not None:
            player_text = self.tiny_font.render(f"Eres el Jugador {self.network.player_id + 1}", True, WHITE)
            self.screen.blit(player_text, (width//2 - player_text.get_width()//2, height//2 + 20))
            
        pygame.display.update()
        
    def draw_waiting_message(self):
        """Dibuja mensaje de espera"""
        pygame.draw.rect(self.screen, BLACK, (0, 0, width, SQUARESIZE))
        wait_text = self.small_font.render("ESPERANDO AL OTRO JUGADOR...", True, GRAY)
        self.screen.blit(wait_text, (width//2 - wait_text.get_width()//2, 30))
        
    def draw_online_status(self):
        """Dibuja el estado del juego online"""
        if not self.network or not self.network.connected:
            return
            
        state = self.network.get_state()
        
        pygame.draw.rect(self.screen, BLACK, (0, 0, width, SQUARESIZE))
        
        if state["status"] == "waiting":
            wait_text = self.small_font.render("ESPERANDO JUGADORES...", True, GRAY)
            self.screen.blit(wait_text, (width//2 - wait_text.get_width()//2, 30))
            
        elif state["game_over"]:
            if state["winner"] is not None:
                if state["winner"] == state["player_id"]:
                    win_text = self.small_font.render("GANASTE!", True, GREEN)
                else:
                    win_text = self.small_font.render("PERDISTE", True, RED)
            else:
                win_text = self.small_font.render("EMPATE!", True, YELLOW)
            self.screen.blit(win_text, (width//2 - win_text.get_width()//2, 30))
            
        elif state["is_my_turn"]:
            my_color = RED if state["player_id"] == 0 else YELLOW
            pos_x = pygame.mouse.get_pos()[0]
            pygame.draw.circle(self.screen, my_color, (pos_x, int(SQUARESIZE / 2)), RADIUS)
        else:
            self.draw_waiting_message()
            
    def draw_local_top_bar(self):
        """Dibuja la barra superior para modo local"""
        pygame.draw.rect(self.screen, BLACK, (0, 0, width, SQUARESIZE))
        pos_x = int(pygame.mouse.get_pos()[0])
        if self.turn == 0:
            pygame.draw.circle(self.screen, RED, (pos_x, int(SQUARESIZE / 2)), RADIUS)
        else:
            pygame.draw.circle(self.screen, YELLOW, (pos_x, int(SQUARESIZE / 2)), RADIUS)
            
    def draw_winner_local(self):
        """Dibuja el mensaje de victoria en modo local"""
        if self.turn == 0:
            label = self.big_font.render("JUGADOR 1 GANA!", True, RED)
        else:
            label = self.big_font.render("JUGADOR 2 GANA!", True, YELLOW)
        self.screen.blit(label, (40, 10))
        
    def handle_menu_click(self, pos):
        """Maneja clicks en el menu"""
        x, y = pos
        # Boton Local (150, 200, 400, 80)
        if 150 <= x <= 550 and 200 <= y <= 280:
            return "local"
        # Boton Online (150, 320, 400, 80)
        if 150 <= x <= 550 and 320 <= y <= 400:
            return "online"
        return None
        
    def run_local(self):
        """Ejecuta el juego en modo local"""
        pygame.display.set_caption("Cuatro en Linea - Modo Local")
        self.draw_board(self.board)
        
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    
                if event.type == pygame.MOUSEMOTION:
                    if not self.game_over:
                        self.draw_local_top_bar()
                        self.draw_board(self.board)
                        pygame.display.update()
                    
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if self.game_over:
                        # Reiniciar
                        self.reset_game()
                        self.draw_board(self.board)
                        continue
                        
                    pos_x = event.pos[0]
                    col = int(math.floor(pos_x / SQUARESIZE))
                    
                    if self.is_valid_location(self.board, col):
                        row = self.get_next_open_row(self.board, col)
                        piece = 1 if self.turn == 0 else 2
                        self.drop_piece(self.board, row, col, piece)
                        
                        if self.winning_move(self.board, piece):
                            self.game_over = True
                            self.winner = self.turn
                            self.draw_local_top_bar()
                            self.draw_board(self.board)
                            self.draw_winner_local()
                            pygame.display.update()
                            pygame.time.wait(500)
                        elif self.is_board_full(self.board):
                            self.game_over = True
                            self.winner = None
                            label = self.big_font.render("EMPATE!", True, YELLOW)
                            self.screen.blit(label, (width//2 - label.get_width()//2, 10))
                            pygame.display.update()
                            pygame.time.wait(500)
                        else:
                            self.turn = 1 - self.turn
                            self.draw_local_top_bar()
                            self.draw_board(self.board)
                            pygame.display.update()
                            
    def run_online(self):
        """Ejecuta el juego en modo online"""
        server = self.get_server_address()
        if not server:
            return
            
        pygame.display.set_caption("Cuatro en Linea - Conectando...")
        self.show_connection_status("Conectando al servidor...")
        
        self.network = NetworkClient()
        if not self.network.connect(server):
            messagebox.showerror("Error", "No se pudo conectar al servidor")
            return
            
        # Esperar conexion inicial
        timeout = 0
        while self.network.player_id is None and self.network.connected and timeout < 100:
            pygame.time.wait(50)
            timeout += 1
            
        if not self.network.connected:
            messagebox.showerror("Error", "Se perdio la conexion")
            return
            
        pygame.display.set_caption(f"Cuatro en Linea - Jugador {self.network.player_id + 1}")
        
        running = True
        clock = pygame.time.Clock()
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                    
                if event.type == pygame.MOUSEBUTTONDOWN:
                    state = self.network.get_state()
                    if state["game_over"]:
                        # Reiniciar
                        self.network.send({"type": "reset"})
                        continue
                        
                    if state["is_my_turn"] and state["status"] == "playing":
                        pos_x = event.pos[0]
                        col = int(math.floor(pos_x / SQUARESIZE))
                        self.network.send_move(col)
                        
            # Actualizar estado desde red
            state = self.network.get_state()
            
            if state["board"]:
                self.board = state["board"]
                self.turn = state["turn"]
                self.game_over = state["game_over"]
                
            # Dibujar
            self.draw_online_status()
            self.draw_board(self.board)
            pygame.display.update()
            
            clock.tick(60)
            
        self.network.disconnect()
        
    def run(self):
        """Ejecuta el juego"""
        in_menu = True
        
        while in_menu:
            self.draw_menu()
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                    
                if event.type == pygame.MOUSEBUTTONDOWN:
                    mode = self.handle_menu_click(event.pos)
                    if mode:
                        in_menu = False
                        self.mode = mode
                        
        if self.mode == "local":
            self.run_local()
        elif self.mode == "online":
            self.run_online()
            
        pygame.quit()
        sys.exit()

if __name__ == "__main__":
    game = ConnectFour()
    game.run()
