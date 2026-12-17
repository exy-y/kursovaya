import os
import sqlite3
import tkinter as tk
from tkinter import messagebox
 
# размер доски и обозначения для клеток
SIZE = 8
EMPTY = 0
WHITE = 1
BLACK = -1
 
# база лежит в той же папке что и программа
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_FILE = os.path.join(BASE_DIR, "users.db")
 
# ключ чтобы шифровать пароли
SECRET_KEY = "SODOK_KEY"
SEARCH_DEPTH = 3
 
# чем ближе к центру тем больше вес клетки
POLE_SC = [
    [1, 2, 3, 4, 4, 3, 2, 1],
    [2, 3, 4, 5, 5, 4, 3, 2],
    [3, 4, 5, 6, 6, 5, 4, 3],
    [4, 5, 6, 7, 7, 6, 5, 4],
    [4, 5, 6, 7, 7, 6, 5, 4],
    [3, 4, 5, 6, 6, 5, 4, 3],
    [2, 3, 4, 5, 5, 4, 3, 2],
    [1, 2, 3, 4, 4, 3, 2, 1],
]
 
# так стоят фигуры в начале игры
START_BOARD = [
    [BLACK, BLACK, BLACK, BLACK, BLACK, BLACK, BLACK, BLACK],
    [EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY],
    [BLACK, BLACK, BLACK, BLACK, BLACK, BLACK, BLACK, BLACK],
    [EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY],
    [EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY],
    [WHITE, WHITE, WHITE, WHITE, WHITE, WHITE, WHITE, WHITE],
    [EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY, EMPTY],
    [WHITE, WHITE, WHITE, WHITE, WHITE, WHITE, WHITE, WHITE],
]
 
 
def encrypt_password(password):
    # к каждому байту пароля прибавляем байт ключа, потом переводим в hex
    pass_bytes = password.encode("utf-8")
    key_bytes = SECRET_KEY.encode("utf-8")
    encrypted = []
 
    for i in range(len(pass_bytes)):
        b = pass_bytes[i]
        k = key_bytes[i % len(key_bytes)]
        new_b = (b + k) % 256
        encrypted.append(new_b)
 
    return bytes(encrypted).hex()
 
 
def decrypt_password(cipher_text):
    # тут всё наоборот, вычитаем байт ключа
    cipher_bytes = bytes.fromhex(cipher_text)
    key_bytes = SECRET_KEY.encode("utf-8")
    decrypted = []
 
    for i in range(len(cipher_bytes)):
        b = cipher_bytes[i]
        k = key_bytes[i % len(key_bytes)]
        old_b = (b - k) % 256
        decrypted.append(old_b)
 
    return bytes(decrypted).decode("utf-8")
 
 
# создаём таблицу, если её ещё нет
def init_database():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()
 
 
# ищем пароль пользователя, если такого нет то вернём None
def find_user_password(username):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("SELECT password FROM users WHERE username = ?", (username,))
    row = cursor.fetchone()
    conn.close()
 
    if row is None:
        return None
 
    return decrypt_password(row[0])
 
 
# добавляем нового пользователя, пароль шифруем
def register_user(username, password):
    enc_pass = encrypt_password(password)
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO users (username, password) VALUES (?, ?)",
        (username, enc_pass)
    )
    conn.commit()
    conn.close()
 
 
# копия доски, чтобы при переборе не портить настоящую
def copy_board(board):
    new_board = []
    for r in range(SIZE):
        row = []
        for c in range(SIZE):
            row.append(board[r][c])
        new_board.append(row)
    return new_board
 
 
# проверка что клетка не вышла за поле
def inside_board(r, c):
    if r < 0 or r >= SIZE:
        return False
    if c < 0 or c >= SIZE:
        return False
    return True
 
 
# считаем сколько фигур у игрока
def count_pieces(board, player):
    total = 0
    for r in range(SIZE):
        for c in range(SIZE):
            if board[r][c] == player:
                total += 1
    return total
 
 
# фигура ходит по прямой на любое число свободных клеток
def get_moves(board, player, position):
    r, c = position
    if not inside_board(r, c):
        return []
    if board[r][c] != player:
        return []
 
    moves = []
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
 
    for dr, dc in directions:
        nr = r + dr
        nc = c + dc
        while inside_board(nr, nc) and board[nr][nc] == EMPTY:
            moves.append((nr, nc))
            nr += dr
            nc += dc
 
    return moves
 
 
# все ходы всех фигур игрока
def all_moves(board, player):
    moves = []
    for r in range(SIZE):
        for c in range(SIZE):
            if board[r][c] == player:
                dest_list = get_moves(board, player, (r, c))
                for dest in dest_list:
                    moves.append(((r, c), dest))
    return moves
 
 
def find_captures(board, player, destination):
    r, c = destination
    enemy = -player
    captured = []
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
 
    # апит: цепочка фигур врага зажата между нашими фигурами
    for dr, dc in directions:
        line = []
        nr = r + dr
        nc = c + dc
 
        while inside_board(nr, nc) and board[nr][nc] == enemy:
            line.append((nr, nc))
            nr += dr
            nc += dc
 
        if len(line) > 0 and inside_board(nr, nc) and board[nr][nc] == player:
            for pos in line:
                if pos not in captured:
                    captured.append(pos)
 
    # содок по вертикали: враги сверху и снизу
    up_pos = (r - 1, c)
    down_pos = (r + 1, c)
    if inside_board(up_pos[0], up_pos[1]) and inside_board(down_pos[0], down_pos[1]):
        if board[up_pos[0]][up_pos[1]] == enemy and board[down_pos[0]][down_pos[1]] == enemy:
            if up_pos not in captured:
                captured.append(up_pos)
            if down_pos not in captured:
                captured.append(down_pos)
 
    # содок по горизонтали: враги слева и справа
    left_pos = (r, c - 1)
    right_pos = (r, c + 1)
    if inside_board(left_pos[0], left_pos[1]) and inside_board(right_pos[0], right_pos[1]):
        if board[left_pos[0]][left_pos[1]] == enemy and board[right_pos[0]][right_pos[1]] == enemy:
            if left_pos not in captured:
                captured.append(left_pos)
            if right_pos not in captured:
                captured.append(right_pos)
 
    return captured
 
 
# двигаем фигуру и сразу убираем взятые
def make_move(board, player, start, end):
    sr, sc = start
    er, ec = end
 
    board[sr][sc] = EMPTY
    board[er][ec] = player
 
    captured = find_captures(board, player, end)
    for cr, cc in captured:
        board[cr][cc] = EMPTY
 
    return len(captured)
 
 
def evaluate_board(board):
    # плюс хорошо для компьютера, минус для игрока
    score = 0
    for r in range(SIZE):
        for c in range(SIZE):
            piece = board[r][c]
            cell_bonus = POLE_SC[r][c]
            if piece == BLACK:
                score += 100 + cell_bonus
            elif piece == WHITE:
                score -= 100 + cell_bonus
    return score
 
 
def minimax(board, depth, alpha, beta, player, maximizing):
    score = evaluate_board(board)
 
    white_left = count_pieces(board, WHITE)
    black_left = count_pieces(board, BLACK)
 
    if white_left == 0 or black_left == 0:
        return score, None
 
    if depth == 0:
        return score, None
 
    moves = all_moves(board, player)
    if len(moves) == 0:
        return score, None
 
    # сначала смотрим ходы где больше взятых фигур, так отсечений больше
    scored_moves = []
    for start, end in moves:
        temp_board = copy_board(board)
        cap_count = make_move(temp_board, player, start, end)
        scored_moves.append((cap_count, start, end, temp_board))
 
    scored_moves.sort(key=lambda item: item[0], reverse=True)
 
    best_move = None
 
    # компьютер ищет максимум, игрок минимум
    if maximizing:
        best_value = -1000000000
        for cap_count, start, end, temp_board in scored_moves:
            value, _ = minimax(temp_board, depth - 1, alpha, beta, -player, False)
            if value > best_value:
                best_value = value
                best_move = (start, end)
            if best_value > alpha:
                alpha = best_value
            if beta <= alpha:
                break
        return best_value, best_move
    else:
        best_value = 1000000000
        for cap_count, start, end, temp_board in scored_moves:
            value, _ = minimax(temp_board, depth - 1, alpha, beta, -player, True)
            if value < best_value:
                best_value = value
                best_move = (start, end)
            if best_value < beta:
                beta = best_value
            if beta <= alpha:
                break
        return best_value, best_move
 
 
class ApitSodokGame:
    def __init__(self, root, username):
        self.root = root
        self.username = username
        self.root.title("АПИТ СОДОК")
        self.root.resizable(False, False)
 
        self.cell_size = 64
        self.board_px = SIZE * self.cell_size
 
        self.board = copy_board(START_BOARD)
        self.turn = WHITE
        self.selected = None
        self.legal_moves = []
        self.game_over = False
 
        self.create_widgets()
        self.draw_board()
 
    def create_widgets(self):
        self.info_label = tk.Label(self.root, text="", font=("Arial", 12, "bold"))
        self.info_label.pack(pady=(10, 4))
 
        self.canvas = tk.Canvas(
            self.root,
            width=self.board_px,
            height=self.board_px,
            bg="#f1dfb8",
            highlightthickness=0
        )
        self.canvas.pack(padx=10, pady=8)
        self.canvas.bind("<Button-1>", self.on_board_click)
 
        bottom_frame = tk.Frame(self.root)
        bottom_frame.pack(fill="x", padx=12, pady=(0, 12))
 
        new_btn = tk.Button(bottom_frame, text="Новая игра", command=self.reset_game)
        new_btn.pack(side="left")
 
        rules_btn = tk.Button(bottom_frame, text="Правила", command=self.open_rules)
        rules_btn.pack(side="left", padx=8)
 
        exit_btn = tk.Button(bottom_frame, text="Выход", command=self.root.destroy)
        exit_btn.pack(side="right")
 
    def reset_game(self):
        self.board = copy_board(START_BOARD)
        self.turn = WHITE
        self.selected = None
        self.legal_moves = []
        self.game_over = False
        self.draw_board()
 
    def open_rules(self):
        rules_text = (
            "1. У каждого игрока по 16 фигур на 1-й и 3-й линиях.\n"
            "2. Ходить можно по горизонтали или вертикали на любое число свободных клеток.\n"
            "3. Захват Хранителем: зажмите линию фигур противника между своими фигурами.\n"
            "4. Захват Вмешательством: встаньте между двумя фигурами противника.\n"
            "5. Захваченные фигуры снимаются с доски.\n"
            "6. Побеждает тот, кто уничтожит все фигуры соперника или лишит его ходов."
        )
        messagebox.showinfo("Правила игры АПИТ СОДОК", rules_text)
 
    def draw_board(self):
        self.canvas.delete("all")
 
        for r in range(SIZE):
            for c in range(SIZE):
                x1 = c * self.cell_size
                y1 = r * self.cell_size
                x2 = x1 + self.cell_size
                y2 = y1 + self.cell_size
 
                if (r + c) % 2 == 0:
                    cell_color = "#ead6aa"
                else:
                    cell_color = "#d7bd8c"
 
                self.canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill=cell_color,
                    outline="#8b7654",
                    width=1
                )
 
                if self.selected == (r, c):
                    self.canvas.create_rectangle(
                        x1 + 3, y1 + 3, x2 - 3, y2 - 3,
                        outline="#e33b2f",
                        width=4
                    )
 
                if (r, c) in self.legal_moves:
                    self.canvas.create_oval(
                        x1 + 25, y1 + 25, x2 - 25, y2 - 25,
                        fill="#6b9f68",
                        outline=""
                    )
 
                piece = self.board[r][c]
                if piece == WHITE:
                    self.canvas.create_oval(
                        x1 + 9, y1 + 9, x2 - 9, y2 - 9,
                        fill="#f8f8f8",
                        outline="#555555",
                        width=2
                    )
                elif piece == BLACK:
                    self.canvas.create_oval(
                        x1 + 9, y1 + 9, x2 - 9, y2 - 9,
                        fill="#202020",
                        outline="#000000",
                        width=2
                    )
 
        white_count = count_pieces(self.board, WHITE)
        black_count = count_pieces(self.board, BLACK)
 
        if self.turn == WHITE:
            turn_text = "Ваш ход"
        else:
            turn_text = "Ход компьютера"
 
        status_line = (
            f"Игрок: {self.username}  |  {turn_text}  |  "
            f"Ваши фигуры: {white_count}  |  Компьютер: {black_count}"
        )
        self.info_label.config(text=status_line)
 
    def on_board_click(self, event):
        if self.game_over:
            return
        if self.turn != WHITE:
            return
 
        col = event.x // self.cell_size
        row = event.y // self.cell_size
 
        if not inside_board(row, col):
            return
 
        # если фигура выбрана и нажали на подсвеченную клетку, то ходим
        if self.selected is not None and (row, col) in self.legal_moves:
            make_move(self.board, WHITE, self.selected, (row, col))
            self.selected = None
            self.legal_moves = []
            self.turn = BLACK
            self.draw_board()
 
            if self.check_game_over():
                return
 
            self.root.after(150, self.make_computer_turn)
            return
 
        # иначе просто выбираем свою фигуру
        if self.board[row][col] == WHITE:
            self.selected = (row, col)
            self.legal_moves = get_moves(self.board, WHITE, (row, col))
        else:
            self.selected = None
            self.legal_moves = []
 
        self.draw_board()
 
    def make_computer_turn(self):
        if self.game_over:
            return
 
        board_for_search = copy_board(self.board)
        _, best_move = minimax(
            board_for_search,
            SEARCH_DEPTH,
            -1000000000,
            1000000000,
            BLACK,
            True
        )
 
        if best_move is None:
            self.end_game("У компьютера не осталось ходов. Вы победили!")
            return
 
        start, end = best_move
        make_move(self.board, BLACK, start, end)
        self.turn = WHITE
        self.draw_board()
        self.check_game_over()
 
    def check_game_over(self):
        white_count = count_pieces(self.board, WHITE)
        black_count = count_pieces(self.board, BLACK)
 
        if black_count == 0:
            self.end_game("Вы уничтожили все фигуры компьютера. Победа!")
            return True
 
        if white_count == 0:
            self.end_game("Компьютер уничтожил все ваши фигуры. Поражение.")
            return True
 
        possible = all_moves(self.board, self.turn)
        if len(possible) == 0:
            if self.turn == BLACK:
                self.end_game("У компьютера нет ходов. Вы победили!")
            else:
                self.end_game("У вас нет ходов. Компьютер победил.")
            return True
 
        return False
 
    def end_game(self, message):
        self.game_over = True
        messagebox.showinfo("Конец игры", message)
 
 
# окно входа
class LoginScreen:

    def __init__(self, root):
        self.root = root
        self.root.title("АПИТ СОДОК – вход")
        self.root.resizable(False, False)
        init_database()
        self.build_ui()

    def build_ui(self):
        self.main_frame = tk.Frame(self.root, padx=24, pady=20)
        self.main_frame.pack()

        title_label = tk.Label(self.main_frame, text="АПИТ СОДОК", font=("Arial", 18, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 6))

        sub_label = tk.Label(self.main_frame, text="Вход в игру", font=("Arial", 11))
        sub_label.grid(row=1, column=0, columnspan=2, pady=(0, 12))

        login_label = tk.Label(self.main_frame, text="Логин:")
        login_label.grid(row=2, column=0, sticky="e", padx=(0, 8), pady=6)

        self.login_entry = tk.Entry(self.main_frame, width=24)
        self.login_entry.grid(row=2, column=1, pady=6)

        pass_label = tk.Label(self.main_frame, text="Пароль:")
        pass_label.grid(row=3, column=0, sticky="e", padx=(0, 8), pady=6)

        self.pass_entry = tk.Entry(self.main_frame, width=24, show="*")
        self.pass_entry.grid(row=3, column=1, pady=6)
        self.pass_entry.bind("<Return>", lambda event: self.handle_login())

        enter_btn = tk.Button(
            self.main_frame,
            text="Войти",
            command=self.handle_login,
            width=24
        )
        enter_btn.grid(row=4, column=0, columnspan=2, pady=(14, 6))

        note_label = tk.Label(
            self.main_frame,
            text="Нет аккаунта?",
            font=("Arial", 9),
            fg="gray"
        )
        note_label.grid(row=5, column=0, columnspan=2)

        register_btn = tk.Button(
            self.main_frame,
            text="Регистрация",
            command=self.open_register,
            width=24
        )
        register_btn.grid(row=6, column=0, columnspan=2, pady=(2, 0))

    # проверяем логин и пароль
    def handle_login(self):
        username = self.login_entry.get().strip()
        password = self.pass_entry.get()

        if len(username) < 3:
            messagebox.showerror("Ошибка", "Логин должен быть не короче 3 символов.")
            return

        if len(password) < 4:
            messagebox.showerror("Ошибка", "Пароль должен быть не короче 4 символов.")
            return

        saved_password = find_user_password(username)

        if saved_password is None:
            messagebox.showerror("Ошибка", "Пользователь не найден. Пройдите регистрацию.")
            return

        if password != saved_password:
            messagebox.showerror("Ошибка", "Неверный пароль.")
            return

        for widget in self.root.winfo_children():
            widget.destroy()

        ApitSodokGame(self.root, username)

    def open_register(self):
        # прячем окно входа и открываем окно регистрации
        self.root.withdraw()
        RegisterScreen(self.root, self)

    def show_again(self, username=""):
        # возвращаем окно входа обратно
        if username != "":
            self.login_entry.delete(0, tk.END)
            self.login_entry.insert(0, username)
        self.pass_entry.delete(0, tk.END)
        self.root.deiconify()
        self.pass_entry.focus_set()


# окно регистрации
class RegisterScreen:

    def __init__(self, root, login_screen):
        self.login_screen = login_screen
        self.window = tk.Toplevel(root)
        self.window.title("АПИТ СОДОК – регистрация")
        self.window.resizable(False, False)
        self.window.protocol("WM_DELETE_WINDOW", self.go_back)
        self.build_ui()

    def build_ui(self):
        main_frame = tk.Frame(self.window, padx=24, pady=20)
        main_frame.pack()

        title_label = tk.Label(main_frame, text="АПИТ СОДОК", font=("Arial", 18, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=(0, 6))

        sub_label = tk.Label(main_frame, text="Регистрация", font=("Arial", 11))
        sub_label.grid(row=1, column=0, columnspan=2, pady=(0, 12))

        login_label = tk.Label(main_frame, text="Логин:")
        login_label.grid(row=2, column=0, sticky="e", padx=(0, 8), pady=6)

        self.login_entry = tk.Entry(main_frame, width=24)
        self.login_entry.grid(row=2, column=1, pady=6)

        pass_label = tk.Label(main_frame, text="Пароль:")
        pass_label.grid(row=3, column=0, sticky="e", padx=(0, 8), pady=6)

        self.pass_entry = tk.Entry(main_frame, width=24, show="*")
        self.pass_entry.grid(row=3, column=1, pady=6)

        repeat_label = tk.Label(main_frame, text="Повтор пароля:")
        repeat_label.grid(row=4, column=0, sticky="e", padx=(0, 8), pady=6)

        self.repeat_entry = tk.Entry(main_frame, width=24, show="*")
        self.repeat_entry.grid(row=4, column=1, pady=6)
        self.repeat_entry.bind("<Return>", lambda event: self.handle_register())

        register_btn = tk.Button(
            main_frame,
            text="Зарегистрироваться",
            command=self.handle_register,
            width=24
        )
        register_btn.grid(row=5, column=0, columnspan=2, pady=(14, 6))

        back_btn = tk.Button(
            main_frame,
            text="Назад ко входу",
            command=self.go_back,
            width=24
        )
        back_btn.grid(row=6, column=0, columnspan=2)

        self.login_entry.focus_set()

    # проверяем поля и добавляем пользователя
    def handle_register(self):
        username = self.login_entry.get().strip()
        password = self.pass_entry.get()
        repeat = self.repeat_entry.get()

        if len(username) < 3:
            messagebox.showerror("Ошибка", "Логин должен быть не короче 3 символов.", parent=self.window)
            return

        if len(password) < 4:
            messagebox.showerror("Ошибка", "Пароль должен быть не короче 4 символов.", parent=self.window)
            return

        if password != repeat:
            messagebox.showerror("Ошибка", "Пароли не совпадают.", parent=self.window)
            return

        if find_user_password(username) is not None:
            messagebox.showerror("Ошибка", "Такой логин уже занят.", parent=self.window)
            return

        register_user(username, password)
        messagebox.showinfo("Регистрация", "Новый аккаунт успешно создан.", parent=self.window)
        self.window.destroy()
        self.login_screen.show_again(username)

    def go_back(self):
        self.window.destroy()
        self.login_screen.show_again()


if __name__ == "__main__":
    root = tk.Tk()
    LoginScreen(root)
    root.mainloop()
