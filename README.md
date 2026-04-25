# Cuatro en Linea - Juego PyGame

Juego clasico de cuatro en linea (Connect Four) con soporte para dos modos de juego:
- **Local**: Dos jugadores en el mismo ordenador
- **Online**: Dos jugadores conectados via internet/LAN

![Screenshot del juego](readme/readme.jpg)

## Caracteristicas

- **Dos modos de juego**: Local (mismo PC) o Multijugador Online
- **Tablero estandar**: 7 columnas x 6 filas
- **Deteccion automatica de victoria**: Detecta 4 fichas en linea en horizontal, vertical y diagonal
- **Interfaz grafica**: Tablero interactivo con PyGame
- **Servidor dedicado**: Para partidas online con sincronizacion en tiempo real
- **Mensajes de espera**: Indicador visual cuando no es tu turno
- **Reinicio automatico**: El juego se reinicia automaticamente al hacer clic tras ganar

## Requisitos

- Python 3.7 o superior
- PyGame 2.5.0 o superior
- tkinter (incluido por defecto en Python)

## Instalacion

### 1. Crear entorno virtual (recomendado)

```bash
python -m venv .venv
```

### 2. Activar el entorno virtual

**En Windows:**
```bash
.venv\Scripts\activate
```

**En Linux/Mac:**
```bash
source .venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

O alternativamente:
```bash
pip install pygame
```

## Como jugar

1. Ejecutar el juego:
```bash
python CLIENTE-4-LINEA.py
```

2. Selecciona el modo de juego desde el menu principal:
   - **Juego Local**: Dos jugadores en el mismo PC
   - **Multijugador Online**: Juega contra alguien via internet

### Modo Local

- Mueve el mouse sobre la columna donde quieres colocar tu ficha
- Haz clic para soltar la ficha
- Los jugadores alternan turnos automaticamente
- Jugador 1: fichas rojas | Jugador 2: fichas amarillas
- Haz clic tras ganar para reiniciar la partida

### Modo Online

Un jugador debe alojar el servidor y el otro conectarse a el.

**Para el anfitrion (servidor):**

1. Abre una terminal y ejecuta:
```bash
python SERVER-4-LINEA.py
```

2. El servidor mostrara su IP y estara esperando jugadores en el puerto 65432.

3. Comparte tu direccion IP con el otro jugador.

**Para los jugadores (clientes):**

1. Ejecuta el juego: `python CLIENTE-4-LINEA.py`
2. Selecciona "Multijugador Online"
3. Introduce la IP del servidor (ejemplo: `192.168.1.100` o `localhost` si juegas en el mismo PC)
4. Espera a que se conecten ambos jugadores
5. Comienza la partida!

**Durante la partida online:**
- Cuando sea tu turno, veras tu ficha siguiendo el mouse. Haz clic para jugar.
- Cuando NO sea tu turno, veras el mensaje **"ESPERANDO AL OTRO JUGADOR..."** en la barra superior.
- El tablero se actualiza automaticamente cuando el otro jugador mueve.
- Al terminar, haz clic para solicitar una nueva partida.

## Consejos para jugar online

- Si ambos jugadores estan en la misma red (LAN), usa la IP local del servidor.
- Si juegan via internet, el anfitrion necesita abrir/abrir el puerto 65432 en su router (redireccion de puertos).
- Para probar en un solo PC, ejecuta el servidor y dos instancias del cliente. En el segundo cliente, introduce `localhost` como servidor.

## Estructura del proyecto

- `CLIENTE-4-LINEA.py`: Cliente del juego (modo local + online)
- `SERVER-4-LINEA.py`: Servidor multijugador
- `requirements.txt`: Dependencias
- `README.md`: Este archivo
- `readme/readme.jpg`: Captura de pantalla del juego
- `.venv/`: Entorno virtual (no se incluye en git)

## Funcionalidades implementadas

### Cliente
- Menu de seleccion de modo (local/online)
- Conexion TCP al servidor con dialogo de IP
- Thread de recepcion de mensajes para no bloquear PyGame
- Estado sincronizado del tablero en tiempo real
- Indicador visual de turno y mensaje de espera
- Deteccion local de victoria (como respaldo)

### Servidor
- Acepta hasta 2 jugadores simultaneos
- Mantiene el estado del tablero centralizado
- Gestiona turnos alternos
- Valida movimientos y detecta victorias
- Envia actualizaciones a ambos clientes
- Manejo de desconexiones
