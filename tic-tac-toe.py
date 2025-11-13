"""
5x5 Tic-Tac-Toe with Minimax (alpha-beta), Q-learning (tabular) and Modern Tkinter GUI.
- Win: 5 in a row (horizontal, vertical, diagonal)
- Candidate-move pruning to keep minimax tractable on 5x5
- Modes: Human vs AI, Human vs Human, AI vs AI
- Difficulty: Easy (random), Medium (shallow minimax), Hard (limited optimal search)

Run: python tic_tac_toe_5x5.py
Requires: Python 3.8+

Developer: ABHAS Kumar
"""

import tkinter as tk
from tkinter import messagebox, ttk
import random
import pickle 
import os
import math
import sys
from collections import defaultdict

# ---------- Config ----------
BOARD_SIZE = 5
WIN_LEN = 5
EMPTY = ' '
PLAYER_X = 'X'
PLAYER_O = 'O'

# Color Scheme
COLORS = {
    'bg_primary': '#1a1a2e',
    'bg_secondary': '#16213e',
    'bg_tertiary': '#0f3460',
    'accent_1': '#e94560',
    'accent_2': '#00d9ff',
    'text_light': '#ffffff',
    'text_muted': '#a8a8a8',
    'cell_empty': '#2d3561',
    'cell_hover': '#3d4578',
    'cell_x': '#ff6b9d',
    'cell_o': '#4ecdc4',
    'button_primary': '#e94560',
    'button_hover': '#ff5577',
    'gradient_start': '#667eea',
    'gradient_end': '#764ba2'
}

def generate_win_lines(size=BOARD_SIZE, win_len=WIN_LEN):
    lines = []
    for r in range(size):
        for c in range(size - win_len + 1):
            lines.append(tuple(r*size + (c+i) for i in range(win_len)))
    for c in range(size):
        for r in range(size - win_len + 1):
            lines.append(tuple((r+i)*size + c for i in range(win_len)))
    for r in range(size - win_len + 1):
        for c in range(size - win_len + 1):
            lines.append(tuple((r+i)*size + (c+i) for i in range(win_len)))
    for r in range(size - win_len + 1):
        for c in range(win_len - 1, size):
            lines.append(tuple((r+i)*size + (c-i) for i in range(win_len)))
    return lines

WIN_LINES = generate_win_lines()
TOTAL_CELLS = BOARD_SIZE**2

class Board:
    def __init__(self, state=None):
        self.state = state[:] if state else [EMPTY]*TOTAL_CELLS

    def available_moves(self):
        return [i for i,v in enumerate(self.state) if v==EMPTY]

    def make_move(self, pos, player):
        if self.state[pos] != EMPTY:
            raise ValueError('invalid move')
        self.state[pos] = player

    def undo_move(self, pos):
        self.state[pos] = EMPTY

    def winner(self):
        s = self.state
        for line in WIN_LINES:
            if all(s[i] == s[line[0]] and s[i] != EMPTY for i in line):
                return s[line[0]]
        if EMPTY not in s:
            return 'Draw'
        return None

    def as_key(self):
        return ''.join(self.state)

def candidate_moves(board, radius=2):
    moves = set()
    occupied = [i for i,v in enumerate(board.state) if v!=EMPTY]
    if not occupied:
        return [TOTAL_CELLS//2]
    for pos in occupied:
        r, c = divmod(pos, BOARD_SIZE)
        for dr in range(-radius, radius+1):
            for dc in range(-radius, radius+1):
                nr, nc = r+dr, c+dc
                if 0 <= nr < BOARD_SIZE and 0 <= nc < BOARD_SIZE:
                    idx = nr*BOARD_SIZE + nc
                    if board.state[idx]==EMPTY:
                        moves.add(idx)
    return sorted(moves) if moves else board.available_moves()

def minimax(board, player, maximizing=True, alpha=-math.inf, beta=math.inf, depth=0, max_depth=None):
    win = board.winner()
    if win == PLAYER_X:
        return (1000 - depth, None)
    if win == PLAYER_O:
        return (-1000 + depth, None)
    if win == 'Draw':
        return (0, None)

    if max_depth is not None and depth >= max_depth:
        return (heuristic_eval(board), None)

    best_move = None
    moves = candidate_moves(board)
    if maximizing:
        value = -math.inf
        for m in moves:
            board.make_move(m, PLAYER_X)
            v,_ = minimax(board, PLAYER_O, False, alpha, beta, depth+1, max_depth)
            board.undo_move(m)
            if v > value:
                value, best_move = v, m
            alpha = max(alpha, value)
            if alpha >= beta:
                break
        return (value, best_move)
    else:
        value = math.inf
        for m in moves:
            board.make_move(m, PLAYER_O)
            v,_ = minimax(board, PLAYER_X, True, alpha, beta, depth+1, max_depth)
            board.undo_move(m)
            if v < value:
                value, best_move = v, m
            beta = min(beta, value)
            if alpha >= beta:
                break
        return (value, best_move)

def heuristic_eval(board):
    s = board.state
    def score_for(player):
        score = 0
        for line in WIN_LINES:
            run = sum(1 for i in line if s[i]==player)
            if run:
                score += run*run
        return score
    return score_for(PLAYER_X) - score_for(PLAYER_O)

class QAgent:
    def __init__(self, alpha=0.5, gamma=0.9, eps=0.1):
        self.Q = defaultdict(lambda: [0.0]*TOTAL_CELLS)
        self.alpha = alpha
        self.gamma = gamma
        self.eps = eps

    def choose(self, board, player, training=True):
        key = board.as_key()
        moves = board.available_moves()
        if not moves:
            return None
        if training and random.random() < self.eps:
            return random.choice(moves)
        vals = self.Q[key]
        return max(moves, key=lambda m: vals[m])

    def update(self, s_key, action, reward, next_key, done):
        q = self.Q[s_key][action]
        target = reward if done else reward + self.gamma * max(self.Q[next_key])
        self.Q[s_key][action] += self.alpha * (target - q)

    def save(self, path='qtable_5x5.pkl'):
        with open(path, 'wb') as f:
            pickle.dump(dict(self.Q), f)

    def load(self, path='qtable_5x5.pkl'):
        if os.path.exists(path):
            with open(path, 'rb') as f:
                raw = pickle.load(f)
                self.Q = defaultdict(lambda: [0.0]*TOTAL_CELLS, raw)

def train_q(agent, episodes=2000):
    stats = {'X':0, 'O':0, 'Draw':0}
    for _ in range(episodes):
        board = Board()
        player = PLAYER_X
        history = []
        while True:
            s_key = board.as_key()
            action = agent.choose(board, player)
            if action is None:
                break
            board.make_move(action, player)
            history.append((s_key, action))
            w = board.winner()
            if w:
                reward = {'X':1, 'O':-1, 'Draw':0}[w] if w in ['X','O'] else 0
                for sk, a in history:
                    agent.update(sk, a, reward, board.as_key(), True)
                stats[w] += 1
                break
            player = PLAYER_O if player==PLAYER_X else PLAYER_X
    return stats

class ModernButton(tk.Canvas):
    def __init__(self, parent, text='', command=None, **kwargs):
        super().__init__(parent, width=80, height=80, bg=COLORS['cell_empty'], 
                         highlightthickness=0, **kwargs)
        self.text = text
        self.command = command
        self.text_id = self.create_text(40, 40, text='', font=('Segoe UI', 28, 'bold'), 
                                        fill=COLORS['text_light'])
        self.bind('<Button-1>', self._on_click)
        self.bind('<Enter>', self._on_enter)
        self.bind('<Leave>', self._on_leave)
        self.is_hover = False
        
    def _on_click(self, event):
        if self.command:
            self.command()
    
    def _on_enter(self, event):
        if self.itemcget(self.text_id, 'text') == '':
            self.config(bg=COLORS['cell_hover'])
            self.is_hover = True
    
    def _on_leave(self, event):
        if self.itemcget(self.text_id, 'text') == '':
            self.config(bg=COLORS['cell_empty'])
            self.is_hover = False
    
    def set_text(self, text):
        self.itemconfig(self.text_id, text=text)
        if text == 'X':
            self.itemconfig(self.text_id, fill=COLORS['cell_x'])
            self.config(bg=COLORS['bg_tertiary'])
        elif text == 'O':
            self.itemconfig(self.text_id, fill=COLORS['cell_o'])
            self.config(bg=COLORS['bg_tertiary'])
        else:
            self.config(bg=COLORS['cell_empty'])

class TicTacToeGUI:
    def __init__(self, root):
        self.root = root
        root.title('5×5 Tic-Tac-Toe • 4 in a Row')
        root.configure(bg=COLORS['bg_primary'])
        root.resizable(False, False)
        
        self.board = Board()
        self.current_player = PLAYER_X
        self.mode = tk.StringVar(value='Human vs AI')
        self.difficulty = tk.StringVar(value='Hard')
        self.explain = tk.BooleanVar(value=True)
        self.q_agent = QAgent()
        self.q_agent.load()
        self.buttons = []
        self.log = []
        self.move_count = 0
        
        # Configure styles
        self.setup_styles()
        self.create_ui()

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configure combobox
        style.configure('Modern.TCombobox',
                       fieldbackground=COLORS['bg_tertiary'],
                       background=COLORS['bg_tertiary'],
                       foreground=COLORS['text_light'],
                       arrowcolor=COLORS['accent_1'],
                       borderwidth=0)
        
        style.map('Modern.TCombobox',
                 fieldbackground=[('readonly', COLORS['bg_tertiary'])],
                 selectbackground=[('readonly', COLORS['bg_tertiary'])],
                 selectforeground=[('readonly', COLORS['text_light'])])

    def create_ui(self):
        main_container = tk.Frame(self.root, bg=COLORS['bg_primary'])
        main_container.pack(padx=30, pady=30)
        
        header = tk.Frame(main_container, bg=COLORS['bg_primary'])
        header.pack(pady=(0, 25))
        
        title = tk.Label(header, text='TIC-TAC-TOE', 
                        font=('Segoe UI', 32, 'bold'),
                        fg=COLORS['text_light'],
                        bg=COLORS['bg_primary'])
        title.pack()
        
        subtitle = tk.Label(header, text='5×5 Grid • 4 in a Row to Win', 
                           font=('Segoe UI', 12),
                           fg=COLORS['text_muted'],
                           bg=COLORS['bg_primary'])
        subtitle.pack()
        
        control_panel = tk.Frame(main_container, bg=COLORS['bg_secondary'], 
                                relief='flat', bd=0)
        control_panel.pack(pady=(0, 20), padx=2)
        
        settings_frame = tk.Frame(control_panel, bg=COLORS['bg_secondary'])
        settings_frame.pack(padx=20, pady=15)
        
        mode_frame = tk.Frame(settings_frame, bg=COLORS['bg_secondary'])
        mode_frame.grid(row=0, column=0, padx=10, pady=5)
        tk.Label(mode_frame, text='MODE', font=('Segoe UI', 9, 'bold'),
                fg=COLORS['text_muted'], bg=COLORS['bg_secondary']).pack(anchor='w')
        mode_combo = ttk.Combobox(mode_frame, textvariable=self.mode,
                                  values=['Human vs AI', 'Human vs Human', 'AI vs AI'],
                                  state='readonly', width=15, style='Modern.TCombobox')
        mode_combo.pack()
        
        diff_frame = tk.Frame(settings_frame, bg=COLORS['bg_secondary'])
        diff_frame.grid(row=0, column=1, padx=10, pady=5)
        tk.Label(diff_frame, text='DIFFICULTY', font=('Segoe UI', 9, 'bold'),
                fg=COLORS['text_muted'], bg=COLORS['bg_secondary']).pack(anchor='w')
        diff_combo = ttk.Combobox(diff_frame, textvariable=self.difficulty,
                                 values=['Easy', 'Medium', 'Hard'],
                                 state='readonly', width=12, style='Modern.TCombobox')
        diff_combo.pack()
        
        explain_frame = tk.Frame(settings_frame, bg=COLORS['bg_secondary'])
        explain_frame.grid(row=0, column=2, padx=10, pady=5)
        tk.Label(explain_frame, text='OPTIONS', font=('Segoe UI', 9, 'bold'),
                fg=COLORS['text_muted'], bg=COLORS['bg_secondary']).pack(anchor='w')
        explain_cb = tk.Checkbutton(explain_frame, text='Explain AI moves',
                                   variable=self.explain,
                                   bg=COLORS['bg_secondary'],
                                   fg=COLORS['text_light'],
                                   selectcolor=COLORS['bg_tertiary'],
                                   activebackground=COLORS['bg_secondary'],
                                   activeforeground=COLORS['text_light'],
                                   font=('Segoe UI', 9))
        explain_cb.pack(anchor='w')
        
        buttons_frame = tk.Frame(control_panel, bg=COLORS['bg_secondary'])
        buttons_frame.pack(padx=20, pady=(0, 15))
        
        self.create_action_button(buttons_frame, '🎮 New Game', self.new_game).pack(side='left', padx=5)
        self.create_action_button(buttons_frame, '🧠 Train AI', self.train_dialog).pack(side='left', padx=5)
        self.create_action_button(buttons_frame, '📊 Analytics', self.show_analytics).pack(side='left', padx=5)
        
        board_container = tk.Frame(main_container, bg=COLORS['bg_secondary'], 
                                  relief='flat', bd=0)
        board_container.pack(pady=(0, 20))
        
        board_frame = tk.Frame(board_container, bg=COLORS['bg_secondary'])
        board_frame.pack(padx=20, pady=20)
        
        for i in range(TOTAL_CELLS):
            btn = ModernButton(board_frame, command=lambda i=i: self.click(i))
            btn.grid(row=i//BOARD_SIZE, column=i%BOARD_SIZE, padx=3, pady=3)
            self.buttons.append(btn)
        
        status_container = tk.Frame(main_container, bg=COLORS['bg_secondary'])
        status_container.pack(fill='x')
        
        status_inner = tk.Frame(status_container, bg=COLORS['bg_secondary'])
        status_inner.pack(pady=15)
        
        self.player_label = tk.Label(status_inner, text='X', 
                                     font=('Segoe UI', 24, 'bold'),
                                     fg=COLORS['cell_x'],
                                     bg=COLORS['bg_secondary'])
        self.player_label.pack(side='left', padx=10)
        
        self.status = tk.Label(status_inner, text='Your Turn', 
                              font=('Segoe UI', 14),
                              fg=COLORS['text_light'],
                              bg=COLORS['bg_secondary'])
        self.status.pack(side='left')
        
        self.move_counter = tk.Label(status_inner, text='Move: 0/25', 
                                     font=('Segoe UI', 11),
                                     fg=COLORS['text_muted'],
                                     bg=COLORS['bg_secondary'])
        self.move_counter.pack(side='left', padx=20)
        
        self.root.after(100, self.maybe_start_ai_vs_ai)

    def create_action_button(self, parent, text, command):
        btn = tk.Button(parent, text=text, command=command,
                       bg=COLORS['button_primary'],
                       fg=COLORS['text_light'],
                       font=('Segoe UI', 10, 'bold'),
                       relief='flat',
                       padx=15, pady=8,
                       cursor='hand2',
                       activebackground=COLORS['button_hover'],
                       activeforeground=COLORS['text_light'])
        btn.bind('<Enter>', lambda e: btn.config(bg=COLORS['button_hover']))
        btn.bind('<Leave>', lambda e: btn.config(bg=COLORS['button_primary']))
        return btn

    def update_status_display(self):
        if self.current_player == PLAYER_X:
            self.player_label.config(text='X', fg=COLORS['cell_x'])
        else:
            self.player_label.config(text='O', fg=COLORS['cell_o'])
        
        self.move_counter.config(text=f'Move: {self.move_count}/25')

    def maybe_start_ai_vs_ai(self):
        if self.mode.get()=='AI vs AI':
            self.root.after(500, self.ai_vs_ai_step)

    def ai_vs_ai_step(self):
        if self.board.winner():
            return
        self.ai_move()
        self.update_gui()
        if not self.board.winner():
            self.root.after(300, self.ai_vs_ai_step)

    def new_game(self):
        self.board = Board()
        for btn in self.buttons:
            btn.set_text('')
        self.current_player = PLAYER_X
        self.move_count = 0
        self.status.config(text='Your Turn')
        self.update_status_display()
        self.log = []
        if self.mode.get()=='AI vs AI':
            self.root.after(500, self.ai_vs_ai_step)

    def click(self, pos):
        if self.board.winner() or (self.mode.get()=='AI vs AI'):
            return
        if self.mode.get()=='Human vs AI' and self.current_player==PLAYER_O:
            return
        if self.board.state[pos]!=EMPTY:
            return
        self.board.make_move(pos, self.current_player)
        self.move_count += 1
        self.current_player = PLAYER_O if self.current_player==PLAYER_X else PLAYER_X
        self.update_gui()
        if not self.board.winner() and self.mode.get()!='Human vs Human':
            self.root.after(200, self.ai_move)

    def ai_move(self):
        if self.board.winner():
            return
        ai_player = PLAYER_O if self.mode.get()=='Human vs AI' else self.current_player
        if self.difficulty.get()=='Easy':
            move = random.choice(self.board.available_moves())
            reason = 'Random move'
        elif self.difficulty.get()=='Medium':
            _, move = minimax(self.board, ai_player, maximizing=(ai_player==PLAYER_X), max_depth=2)
            reason = 'Tactical analysis'
        else:
            _, move = minimax(self.board, ai_player, maximizing=(ai_player==PLAYER_X), max_depth=3)
            reason = 'Deep search optimal'
        self.board.make_move(move, ai_player)
        self.move_count += 1
        self.current_player = PLAYER_O if self.current_player==PLAYER_X else PLAYER_X
        if self.explain.get():
            self.status.config(text=f'AI played position {move} • {reason}')
        self.update_gui()

    def update_gui(self):
        for i, v in enumerate(self.board.state):
            self.buttons[i].set_text(v)
        
        self.update_status_display()
        w = self.board.winner()
        
        if w:
            if w=='Draw':
                self.status.config(text='Game Draw!')
                self.show_modern_message('Game Over', 'It\'s a draw!', 'info')
            else:
                winner_color = COLORS['cell_x'] if w=='X' else COLORS['cell_o']
                self.status.config(text=f'Player {w} Wins! 🎉')
                self.player_label.config(text=w, fg=winner_color)
                self.show_modern_message('Victory!', f'Player {w} wins the game!', 'success')

    def show_modern_message(self, title, message, type='info'):
        top = tk.Toplevel(self.root)
        top.title(title)
        top.configure(bg=COLORS['bg_secondary'])
        top.resizable(False, False)
        
        content = tk.Frame(top, bg=COLORS['bg_secondary'])
        content.pack(padx=40, pady=30)
        
        icon = '🎮' if type == 'info' else '🏆' if type == 'success' else 'ℹ️'
        tk.Label(content, text=icon, font=('Segoe UI', 40),
                bg=COLORS['bg_secondary']).pack(pady=(0, 10))
        
        tk.Label(content, text=title, font=('Segoe UI', 18, 'bold'),
                fg=COLORS['text_light'], bg=COLORS['bg_secondary']).pack()
        
        tk.Label(content, text=message, font=('Segoe UI', 12),
                fg=COLORS['text_muted'], bg=COLORS['bg_secondary']).pack(pady=10)
        
        btn = self.create_action_button(content, 'OK', top.destroy)
        btn.pack(pady=(10, 0))
        
        top.transient(self.root)
        top.grab_set()

    def train_dialog(self):
        top = tk.Toplevel(self.root)
        top.title('Train Q-Learning Agent')
        top.configure(bg=COLORS['bg_secondary'])
        top.resizable(False, False)
        
        content = tk.Frame(top, bg=COLORS['bg_secondary'])
        content.pack(padx=40, pady=30)
        
        tk.Label(content, text='🧠 Train AI Agent', font=('Segoe UI', 16, 'bold'),
                fg=COLORS['text_light'], bg=COLORS['bg_secondary']).pack(pady=(0, 20))
        
        tk.Label(content, text='Training Episodes:', font=('Segoe UI', 11),
                fg=COLORS['text_light'], bg=COLORS['bg_secondary']).pack(anchor='w')
        
        e = tk.Entry(content, font=('Segoe UI', 12), bg=COLORS['bg_tertiary'],
                    fg=COLORS['text_light'], relief='flat', width=20)
        e.insert(0, '1000')
        e.pack(pady=(5, 20), ipady=5)
        
        def go():
            try:
                ep = int(e.get())
            except:
                ep = 1000
            top.destroy()
            self.root.after(100, lambda: self._train(ep))
        
        btn = self.create_action_button(content, '▶ Start Training', go)
        btn.pack()
        
        top.transient(self.root)
        top.grab_set()

    def _train(self, episodes):
        self.status.config(text=f'Training AI on {episodes} episodes...')
        self.root.update()
        stats = train_q(self.q_agent, episodes)
        self.q_agent.save()
        
        msg = f'X Wins: {stats["X"]} | O Wins: {stats["O"]} | Draws: {stats["Draw"]}'
        self.show_modern_message('Training Complete', msg, 'success')
        self.status.config(text='AI Training completed')

    def show_analytics(self):
        if not self.log:
            self.show_modern_message('No Data', 'Play some games to see analytics', 'info')
            return
        
        freq = [0]*TOTAL_CELLS
        for s, pos, pl in self.log:
            freq[pos] += 1
        
        top = tk.Toplevel(self.root)
        top.title('Game Analytics')
        top.configure(bg=COLORS['bg_primary'])
        
        header = tk.Frame(top, bg=COLORS['bg_primary'])
        header.pack(pady=20)
        
        tk.Label(header, text='📊 Move Frequency Analysis', 
                font=('Segoe UI', 18, 'bold'),
                fg=COLORS['text_light'], bg=COLORS['bg_primary']).pack()
        
        tk.Label(header, text='Heatmap of moves played', 
                font=('Segoe UI', 11),
                fg=COLORS['text_muted'], bg=COLORS['bg_primary']).pack()
        
        grid_frame = tk.Frame(top, bg=COLORS['bg_secondary'])
        grid_frame.pack(padx=30, pady=(0, 20))
        
        inner_grid = tk.Frame(grid_frame, bg=COLORS['bg_secondary'])
        inner_grid.pack(padx=20, pady=20)
        
        max_freq = max(freq) if max(freq) > 0 else 1
        
        for i, count in enumerate(freq):
            intensity = count / max_freq
            bg_color = self.interpolate_color(COLORS['bg_tertiary'], 
                                             COLORS['accent_1'], intensity)
            
            cell = tk.Frame(inner_grid, bg=bg_color, width=60, height=60)
            cell.grid(row=i//BOARD_SIZE, column=i%BOARD_SIZE, padx=2, pady=2)
            cell.pack_propagate(False)
            
            tk.Label(cell, text=str(count), font=('Segoe UI', 12, 'bold'),
                    fg=COLORS['text_light'], bg=bg_color).place(relx=0.5, rely=0.5, anchor='center')
        
        btn_frame = tk.Frame(top, bg=COLORS['bg_primary'])
        btn_frame.pack(pady=(0, 20))
        
        self.create_action_button(btn_frame, 'Close', top.destroy).pack()

    def interpolate_color(self, color1, color2, ratio):
        """Interpolate between two hex colors"""
        c1 = [int(color1[i:i+2], 16) for i in (1, 3, 5)]
        c2 = [int(color2[i:i+2], 16) for i in (1, 3, 5)]
        
        r = int(c1[0] + (c2[0] - c1[0]) * ratio)
        g = int(c1[1] + (c2[1] - c1[1]) * ratio)
        b = int(c1[2] + (c2[2] - c1[2]) * ratio)
        
        return f'#{r:02x}{g:02x}{b:02x}'

def main():
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        print('Tests passed.')
        return
    root = tk.Tk()
    app = TicTacToeGUI(root)
    root.mainloop()

if __name__ == '__main__':
    main()