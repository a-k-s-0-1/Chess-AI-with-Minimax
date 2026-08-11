# Minimax Chess Engine with Tkinter GUI

A complete, feature-rich chess application featuring an intelligent custom Minimax AI engine and a modern, responsive Tkinter desktop GUI. Written entirely in Python.

---

## 🚀 Features

### 🧠 Chess Engine & AI Intelligence
*   **Search Optimizations**:
    *   **Principal Variation Search (PVS)**: Speeds up search paths by performing zero-window searches on non-first moves, ensuring maximal alpha-beta pruning.
    *   **Null Move Pruning (NMP)**: Detects when a position is so winning that passing the turn still preserves a fail-high cutoff, skipping deep subtrees.
    *   **Killer Move Heuristics & MVV-LVA**: Prioritizes quiet moves that caused cutoffs in sister nodes and sorts captures based on Most Valuable Victim - Least Valuable Aggressor.
*   **Strategic Evaluations**:
    *   **Tapered King Safety**: Smoothly transitions the King's Piece-Square Tables (PST) from a protective middlegame structure to an active endgame structure.
    *   **Specialized Endgame Mop-Up Model**: Automatically pushes the opponent's lone king to the corners and edges while bringing the winning king close to force mating nets.
    *   **Pawn Structure Evaluation**: Evaluates pawn chains, penalizes isolated pawns, and rewards advanced passed pawns proportional to their rank.
    *   **Transposition Tables (TT)**: Caches search depths and evaluations to avoid duplicate work on transposed positions.
*   **Built-in Opening Book**: Preloaded with **20+ popular chess openings** (such as the Sicilian Defense, Ruy Lopez, Queen's Gambit, French Defense, and Caro-Kann) to play moves instantly in the opening phase. Supports loading external PolyGlot `.bin` books.

### 🎨 Modern UI/UX Elements
*   **Interactive Drag-and-Drop**: Fluidly drag and drop pieces to execute moves.
*   **Dynamic Evaluation Bar**: A vertical gauge showing the engine's assessment of the board (from White's perspective) capped at $\pm 10.0$ pawns.
*   **Visual Highlights**: Highlight legal destinations for selected pieces, the last played move (soft gold outline), and Kings in check (soft red overlay).
*   **Audio Feedback**: Native, asynchronous move sound effects (ticks on moves, snaps on captures, double warning tone on check).
*   **Takeback / Undo**: Play casual games and step back through moves to correct errors or try alternate branches.
*   **Copy PGN**: Export the current game and copy the Portable Game Notation (PGN) to your clipboard for external analysis.
*   **Difficulty Presets**: Easy, Medium, Hard, and Master presets mapping to appropriate search depths and search heuristics.

---

## 🛠️ Installation & Run

1.  **Clone the Repository**:
    ```bash
    git clone https://github.com/a-k-s-0-1/Chess-AI-with-Minimax.git
    cd Chess-AI-with-Minimax
    ```
2.  **Install Dependencies**:
    ```bash
    pip install python-chess
    ```
3.  **Run the GUI**:
    ```bash
    python shatranj.py
    ```

---

## 📦 Compiling to Standalone `.exe`

To package the entire project into a single double-clickable executable file on Windows:

1.  **Install PyInstaller**:
    ```bash
    pip install pyinstaller
    ```
2.  **Generate the Executable**:
    ```bash
    pyinstaller --onefile --noconsole shatranj.py
    ```
3.  The compiled executable will be located in the `dist/` directory as `shatranj.exe`. You can send this file to anyone on Windows, and they can play immediately without installing Python or python-chess.
