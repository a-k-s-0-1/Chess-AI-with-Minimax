"""
Chess AI with Minimax + Tkinter GUI
Upgrades added:
 - engine thinking display (nodes, time, principal variation)
 - drag-and-drop piece movement
 - optional opening book (polyglot) support (graceful if missing)

Requires: pip install python-chess
Optional: an opening book in PolyGlot .bin format. To use it, pass the path
as the variable OPENING_BOOK_PATH or put it in the same folder and set the
path below.

"""

import chess
import time
import random
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Optional, Tuple, Dict, List

# Optional polyglot
try:
    import chess.polyglot
    POLYGLOT_AVAILABLE = True
except Exception:
    POLYGLOT_AVAILABLE = False

# -------------- Config --------------
OPENING_BOOK_PATH = None  # set to 'book.bin' if you have one, or use GUI to load
SQUARE_SIZE = 64
UNICODE_PIECES = {
    'P': '♙', 'N': '♘', 'B': '♗', 'R': '♖', 'Q': '♕', 'K': '♔',
    'p': '♟', 'n': '♞', 'b': '♝', 'r': '♜', 'q': '♛', 'k': '♚',
}
BOARD_COLOR_1 = '#F0D9B5'
BOARD_COLOR_2 = '#B58863'
HIGHLIGHT = '#A9A9A9'
DRAG_ALPHA = 0.9

# -------------- Engine (return PV) --------------
PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 20000,
}

# small PSTs omitted for brevity, reuse simple ones
PST_PAWN = [0]*64
PST_KNIGHT = [0]*64
PST_BISHOP = [0]*64
PST_ROOK = [0]*64
PST_QUEEN = [0]*64
PST_KING = [0]*64
PIECE_PST = {
    chess.PAWN: PST_PAWN,
    chess.KNIGHT: PST_KNIGHT,
    chess.BISHOP: PST_BISHOP,
    chess.ROOK: PST_ROOK,
    chess.QUEEN: PST_QUEEN,
    chess.KING: PST_KING,
}

def mirror_sq(sq: int) -> int:
    return chess.square_mirror(sq)

class MinimaxEngine:
    def __init__(self, depth: int = 3, use_quiescence: bool = True, opening_book: Optional[str] = None):
        self.max_depth = depth
        self.use_quiescence = use_quiescence
        self.nodes = 0
        self.tt: Dict[str, Tuple[int, List[chess.Move]]] = {}
        self.opening_book_path = opening_book
        self.book = None
        if opening_book and POLYGLOT_AVAILABLE:
            try:
                self.book = chess.polyglot.open_reader(opening_book)
            except Exception:
                self.book = None

    def evaluate(self, board: chess.Board) -> int:
        if board.is_checkmate():
            return -999999 if board.turn else 999999
        if board.is_stalemate() or board.is_insufficient_material():
            return 0
        material = 0
        pst_score = 0
        for piece_type in PIECE_VALUES:
            for sq in board.pieces(piece_type, chess.WHITE):
                material += PIECE_VALUES[piece_type]
                pst_score += PIECE_PST[piece_type][sq]
            for sq in board.pieces(piece_type, chess.BLACK):
                material -= PIECE_VALUES[piece_type]
                pst_score -= PIECE_PST[piece_type][mirror_sq(sq)]
        mobility = len(list(board.legal_moves))
        board.push(chess.Move.null())
        opp_mobility = len(list(board.legal_moves))
        board.pop()
        mobility_score = mobility - opp_mobility
        score = material + pst_score + 10 * mobility_score
        return score if board.turn else -score

    # quiescence returns (score, pv)
    def quiescence(self, board: chess.Board, alpha: int, beta: int) -> Tuple[int, List[chess.Move]]:
        self.nodes += 1
        stand_pat = self.evaluate(board)
        if stand_pat >= beta:
            return beta, []
        if alpha < stand_pat:
            alpha = stand_pat
        best_pv: List[chess.Move] = []
        for move in sorted(board.legal_moves, key=lambda m: board.is_capture(m), reverse=True):
            if not board.is_capture(move):
                continue
            board.push(move)
            score, pv = self.quiescence(board, -beta, -alpha)
            score = -score
            board.pop()
            if score >= beta:
                return beta, [move]
            if score > alpha:
                alpha = score
                best_pv = [move] + pv
        return alpha, best_pv

    # alpha_beta returns (score, pv)
    def alpha_beta(self, board: chess.Board, depth: int, alpha: int, beta: int) -> Tuple[int, List[chess.Move]]:
        self.nodes += 1
        fen = board.board_fen() + (' w' if board.turn else ' b')
        if fen in self.tt:
            tt_score, tt_pv = self.tt[fen]
            # if stored depth >= requested depth we could return, but we don't store depth here; simple cache
            return tt_score, tt_pv

        if depth == 0:
            if self.use_quiescence:
                val, pv = self.quiescence(board, alpha, beta)
                return val, pv
            else:
                return self.evaluate(board), []

        if board.is_game_over():
            return self.evaluate(board), []

        best_score = -9999999
        best_pv: List[chess.Move] = []
        legal_moves = list(board.legal_moves)
        legal_moves.sort(key=lambda m: (board.is_capture(m), bool(m.promotion)), reverse=True)

        for move in legal_moves:
            board.push(move)
            score, pv = self.alpha_beta(board, depth-1, -beta, -alpha)
            score = -score
            board.pop()
            if score > best_score:
                best_score = score
                best_pv = [move] + pv
            if best_score > alpha:
                alpha = best_score
            if alpha >= beta:
                break

        self.tt[fen] = (best_score, best_pv)
        return best_score, best_pv

    def pick_book_move(self, board: chess.Board) -> Optional[chess.Move]:
        if self.book is None or self.opening_book_path is None:
            return None
        try:
            with chess.polyglot.open_reader(self.opening_book_path) as reader:
                entries = list(reader.find_all(board))
                if not entries:
                    return None
                # weighted pick by weight
                total = sum(e.weight for e in entries)
                r = random.randint(1, total)
                s = 0
                for e in entries:
                    s += e.weight
                    if r <= s:
                        return e.move
        except Exception:
            return None

    def search(self, board: chess.Board, max_time: Optional[float] = None) -> Tuple[Optional[chess.Move], Dict]:
        # Try book first
        if board.fullmove_number <= 10 and self.opening_book_path and POLYGLOT_AVAILABLE:
            bm = self.pick_book_move(board)
            if bm:
                return bm, {'from':'book'}

        start = time.time()
        best_move: Optional[chess.Move] = None
        best_score = -9999999
        best_pv: List[chess.Move] = []
        self.nodes = 0

        for depth in range(1, self.max_depth+1):
            self.tt.clear()
            alpha = -9999999
            beta = 9999999
            pv_move = None
            legal_moves = list(board.legal_moves)
            legal_moves.sort(key=lambda m: (board.is_capture(m), bool(m.promotion)), reverse=True)

            for move in legal_moves:
                board.push(move)
                score, pv = self.alpha_beta(board, depth-1, -beta, -alpha)
                score = -score
                board.pop()
                if score > best_score or pv_move is None:
                    best_score = score
                    pv_move = move
                    best_pv = [move] + pv
                if score > alpha:
                    alpha = score
                if max_time and (time.time()-start) > max_time:
                    break
            if pv_move:
                best_move = pv_move
            # time check
            if max_time and (time.time()-start) > max_time:
                break
        elapsed = time.time()-start
        info = {'nodes': self.nodes, 'time': elapsed, 'score': best_score, 'pv': [m.uci() for m in best_pv if m]}
        return best_move, info

# -------------- GUI with drag-and-drop and thinking display --------------
class SetupDialog(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title('Game setup')
        self.resizable(False, False)
        self.result = None

        tk.Label(self, text='Choose side:').grid(row=0, column=0, sticky='w', padx=6, pady=6)
        self.side_var = tk.StringVar(value='white')
        tk.Radiobutton(self, text='White', variable=self.side_var, value='white').grid(row=0, column=1)
        tk.Radiobutton(self, text='Black', variable=self.side_var, value='black').grid(row=0, column=2)

        tk.Label(self, text='Difficulty (depth):').grid(row=1, column=0, sticky='w', padx=6)
        self.depth_spin = tk.Spinbox(self, from_=1, to=6, width=4)
        self.depth_spin.delete(0, 'end')
        self.depth_spin.insert(0, '3')
        self.depth_spin.grid(row=1, column=1, columnspan=2, sticky='w')

        self.q_var = tk.IntVar(value=1)
        tk.Checkbutton(self, text='Quiescence', variable=self.q_var).grid(row=2, column=0, columnspan=3, sticky='w', padx=6, pady=6)

        tk.Button(self, text='Load opening book', command=self.load_book).grid(row=3, column=0, columnspan=3, pady=2)
        tk.Button(self, text='Start Game', command=self.on_start).grid(row=4, column=0, columnspan=3, pady=8)

        master.wait_window(self)

    def load_book(self):
        path = filedialog.askopenfilename(title='Choose polyglot .bin book', filetypes=[('Book files','*.bin;*.epd;*.*')])
        if path:
            global OPENING_BOOK_PATH
            OPENING_BOOK_PATH = path
            messagebox.showinfo('Book loaded', f'Opening book set to: {path}')

    def on_start(self):
        self.result = {
            'side': self.side_var.get(),
            'depth': int(self.depth_spin.get()),
            'quiescence': bool(self.q_var.get()),
            'book': OPENING_BOOK_PATH,
        }
        self.destroy()

class ChessGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('Minimax Chess - Full')
        self.resizable(False, False)

        settings = SetupDialog(self).result or {'side':'white','depth':3,'quiescence':True,'book':None}
        self.human_side = chess.WHITE if settings['side']=='white' else chess.BLACK
        self.flipped = (self.human_side == chess.BLACK)

        self.engine = MinimaxEngine(depth=settings['depth'], use_quiescence=settings['quiescence'], opening_book=settings['book'])
        self.board = chess.Board()

        # UI
        self.canvas = tk.Canvas(self, width=8*SQUARE_SIZE, height=8*SQUARE_SIZE)
        self.canvas.grid(row=0, column=0, rowspan=6)
        ctrl = tk.Frame(self)
        ctrl.grid(row=0, column=1, sticky='nw')

        tk.Label(ctrl, text='Depth:').grid(row=0, column=0)
        self.depth_spin = tk.Spinbox(ctrl, from_=1, to=6, width=4, command=self.change_depth)
        self.depth_spin.delete(0,'end'); self.depth_spin.insert(0,str(self.engine.max_depth)); self.depth_spin.grid(row=0,column=1)
        self.q_var = tk.IntVar(value=1 if self.engine.use_quiescence else 0)
        tk.Checkbutton(ctrl, text='Quiescence', variable=self.q_var, command=self.toggle_q).grid(row=1, column=0, columnspan=2, sticky='w')
        tk.Button(ctrl, text='New Game', command=self.new_game).grid(row=2, column=0, columnspan=2, pady=4)
        tk.Button(ctrl, text='Load book', command=self.load_book).grid(row=3, column=0, columnspan=2, pady=2)
        tk.Button(ctrl, text='Quit', command=self.quit).grid(row=4, column=0, columnspan=2, pady=2)

        tk.Label(ctrl, text='Thinking:').grid(row=5, column=0, columnspan=2)
        self.think_label = tk.Label(ctrl, text='')
        self.think_label.grid(row=6, column=0, columnspan=2)

        tk.Label(ctrl, text='Move history:').grid(row=7, column=0, columnspan=2)
        self.move_list = tk.Listbox(ctrl, width=20, height=12)
        self.move_list.grid(row=8, column=0, columnspan=2, pady=4)

        # drag state
        self.drag_data: Dict[str, Optional[int]] = {'item': None, 'start_sq': None, 'text_id': None}
        self.selected_sq: Optional[int] = None
        self.highlight_squares: List[int] = []

        # bind drag
        self.canvas.bind('<ButtonPress-1>', self.on_press)
        self.canvas.bind('<B1-Motion>', self.on_motion)
        self.canvas.bind('<ButtonRelease-1>', self.on_release)

        self.draw_board()

        if self.human_side == chess.BLACK:
            self.after(200, self.engine_move)

    def load_book(self):
        path = filedialog.askopenfilename(title='Choose polyglot .bin book', filetypes=[('Book files','*.bin;*.epd;*.*')])
        if path:
            self.engine.opening_book_path = path
            try:
                if POLYGLOT_AVAILABLE:
                    self.engine.book = chess.polyglot.open_reader(path)
                    messagebox.showinfo('Book', 'Book loaded')
                else:
                    messagebox.showwarning('Book', 'python-chess polyglot not available')
            except Exception as e:
                messagebox.showwarning('Book', f'Failed to open book: {e}')

    def change_depth(self):
        try:
            val = int(self.depth_spin.get())
        except Exception:
            val = self.engine.max_depth
        self.engine.max_depth = val

    def toggle_q(self):
        self.engine.use_quiescence = bool(self.q_var.get())

    def new_game(self):
        settings = SetupDialog(self).result or {'side':'white','depth':3,'quiescence':True,'book':None}
        self.human_side = chess.WHITE if settings['side']=='white' else chess.BLACK
        self.flipped = (self.human_side == chess.BLACK)
        self.engine = MinimaxEngine(depth=settings['depth'], use_quiescence=settings['quiescence'], opening_book=settings['book'])
        self.board.reset()
        self.move_list.delete(0,'end')
        self.drag_data = {'item': None, 'start_sq': None, 'text_id': None}
        self.selected_sq = None
        self.highlight_squares = []
        self.depth_spin.delete(0,'end'); self.depth_spin.insert(0,str(self.engine.max_depth))
        self.q_var.set(1 if self.engine.use_quiescence else 0)
        self.draw_board()
        if self.human_side == chess.BLACK:
            self.after(200, self.engine_move)

    # coordinate transforms that respect flipping
    def coord_to_square(self, x: int, y: int) -> int:
        file_disp = x // SQUARE_SIZE
        rank_disp = y // SQUARE_SIZE
        if not self.flipped:
            file = file_disp
            rank = 7 - rank_disp
        else:
            file = 7 - file_disp
            rank = rank_disp
        return chess.square(file, rank)

    def square_to_coord(self, sq: int) -> Tuple[int, int]:
        file = chess.square_file(sq)
        rank = chess.square_rank(sq)
        if not self.flipped:
            x = file * SQUARE_SIZE
            y = (7 - rank) * SQUARE_SIZE
        else:
            x = (7 - file) * SQUARE_SIZE
            y = rank * SQUARE_SIZE
        return x, y

    def draw_board(self):
        self.canvas.delete('all')
        for rank in range(8):
            for file in range(8):
                x1 = file * SQUARE_SIZE
                y1 = rank * SQUARE_SIZE
                color = BOARD_COLOR_1 if (file + rank) % 2 == 0 else BOARD_COLOR_2
                self.canvas.create_rectangle(x1, y1, x1 + SQUARE_SIZE, y1 + SQUARE_SIZE, fill=color, outline='')
        for sq in self.highlight_squares:
            x, y = self.square_to_coord(sq)
            self.canvas.create_rectangle(x, y, x + SQUARE_SIZE, y + SQUARE_SIZE, fill=HIGHLIGHT, stipple='gray25', outline='')
        # draw pieces
        for sq in chess.SQUARES:
            piece = self.board.piece_at(sq)
            if piece:
                x, y = self.square_to_coord(sq)
                glyph = UNICODE_PIECES.get(piece.symbol(), piece.symbol())
                self.canvas.create_text(x + SQUARE_SIZE/2, y + SQUARE_SIZE/2, text=glyph, font=('Helvetica', 32), tags=(f'sq{sq}',))

    # Drag handlers
    def on_press(self, event):
        sq = self.coord_to_square(event.x, event.y)
        piece = self.board.piece_at(sq)
        if piece is None:
            return
        # only allow drag if it's human's turn and piece color matches
        if self.board.turn != self.human_side:
            return
        if piece.color != self.human_side:
            return
        # start drag
        self.drag_data['start_sq'] = sq
        x, y = self.square_to_coord(sq)
        glyph = UNICODE_PIECES.get(piece.symbol(), piece.symbol())
        tid = self.canvas.create_text(event.x, event.y, text=glyph, font=('Helvetica', 32), tags=('drag',))
        self.drag_data['item'] = tid
        self.canvas.lift(tid)
        # highlight legal destinations
        self.highlight_squares = [m.to_square for m in self.board.legal_moves if m.from_square == sq]
        self.draw_board()  # redraw to clear stale drag text
        # re-create drag text on top
        tid = self.canvas.create_text(event.x, event.y, text=glyph, font=('Helvetica', 32), tags=('drag',))
        self.drag_data['item'] = tid

    def on_motion(self, event):
        tid = self.drag_data.get('item')
        if tid:
            self.canvas.coords(tid, event.x, event.y)

    def on_release(self, event):
        tid = self.drag_data.get('item')
        start_sq = self.drag_data.get('start_sq')
        if tid:
            self.canvas.delete(tid)
        if start_sq is None:
            return
        to_sq = self.coord_to_square(event.x, event.y)
        move = chess.Move(start_sq, to_sq)
        # promotion handling
        if move.promotion is None and chess.square_rank(to_sq) in (0,7):
            piece = self.board.piece_at(start_sq)
            if piece is not None and piece.piece_type == chess.PAWN:
                move = chess.Move(start_sq, to_sq, promotion=chess.QUEEN)
        if move in self.board.legal_moves:
            self.board.push(move)
            self.move_list.insert('end', self.board.peek().uci())
            self.highlight_squares = []
            self.draw_board()
            self.after(100, self.engine_move)
        else:
            # cancel
            self.highlight_squares = []
            self.draw_board()
        self.drag_data = {'item': None, 'start_sq': None, 'text_id': None}

    def engine_move(self):
        if self.board.is_game_over():
            return
        self.change_depth(); self.toggle_q()
        self.update_idletasks()
        max_time = 4.0 if self.engine.max_depth <= 3 else 8.0
        # run search and update thinking label
        self.think_label.config(text='Thinking...')
        self.update_idletasks()
        move, info = self.engine.search(self.board, max_time=max_time)
        if move is None:
            self.think_label.config(text='No move')
            return
        # show info
        nodes = info.get('nodes', 0)
        elapsed = info.get('time', 0.0)
        pv = info.get('pv', [])
        source = info.get('from','search')
        self.think_label.config(text=f"{source} nodes={nodes} time={elapsed:.2f}s pv={' '.join(pv[:6])}")
        self.board.push(move)
        self.move_list.insert('end', move.uci())
        self.draw_board()

if __name__ == '__main__':
    app = ChessGUI()
    app.mainloop()