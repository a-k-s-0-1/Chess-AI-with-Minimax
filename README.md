# Minimax Chess

Minimax Chess is a fully functional chess application featuring a custom chess engine and a graphical user interface (GUI). It uses the Minimax algorithm with Alpha-Beta pruning and Quiescence search to provide a challenging opponent. The GUI is built with Python's Tkinter library and supports drag-and-drop piece movement.

## Features

-   **Chess Engine**: Uses Minimax algorithm with Alpha-Beta pruning.
-   **Quiescence Search**: Reduces the horizon effect by searching deeper into unstable positions (captures).
-   **GUI**: User-friendly interface built with Tkinter.
-   **Drag-and-Drop**: Intuitive piece movement.
-   **Engine Insights**: Displays real-time thinking process, including nodes searched, time taken, and the principal variation (PV).
-   **Opening Book**: Optional support for PolyGlot (`.bin`) opening books.
-   **Configurable Difficulty**: Adjustable search depth.
-   **Game History**: Displays the list of moves played.

## Prerequisites

-   Python 3.x
-   `python-chess` library

## Installation

1.  Clone or download this repository.
2.  Install the required dependency using pip:

    ```bash
    pip install python-chess
    ```

## Usage

To start the game, run the `shatranj.py` script:

```bash
python shatranj.py
```

### Game Setup
Upon launching, a setup dialog will appear allowing you to configure:
-   **Side**: Choose to play as White or Black.
-   **Difficulty (depth)**: Set the search depth for the engine (default is 3). Higher values make the engine stronger but slower.
-   **Quiescence**: Enable or disable quiescence search (recommended: On).
-   **Load opening book**: Optionally load a PolyGlot `.bin` file before starting.

### Controls
-   **New Game**: Resets the board and opens the setup dialog.
-   **Load book**: Load a different opening book during the game.
-   **Quit**: Exit the application.
-   **Depth**: Adjust the engine's search depth on the fly.
-   **Quiescence**: Toggle quiescence search on/off.

## Opening Book Support

This application supports opening books in the PolyGlot format (`.bin`).
You can download standard opening books (like `book.bin`) from various chess programming resources.

To use an opening book:
1.  Click "Load opening book" in the setup dialog or the main control panel.
2.  Select your `.bin` file.
3.  The engine will now use the book for the initial phase of the game.

## For Developers

The codebase is contained in a single file `shatranj.py` for simplicity. It is divided into two main sections:

1.  **Engine Logic**: Contains the `MinimaxEngine` class, evaluation function, and search algorithms.
2.  **GUI Logic**: Contains the `ChessGUI` class which handles rendering, input events, and the game loop.

Feel free to explore the code to understand how the Minimax algorithm is implemented or to modify the evaluation heuristics.
