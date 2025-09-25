import random
# from tqdm import tqdm
# import csv

# import time
from typing import Protocol
# random.seed(3) 

# settings
SHOW_POS_IN_EMPTY_CARDS = True  # Show position in empty cards (row,column) or not, when printing the board (human agent)
NUMBER_OF_SHUFFLES_ALLOWD = 2 # Number of times the deck can be shuffled before the game starts (not including the initial shuffle)
# colors
RED = "\033[31m"
BLACK = "\033[30m"
BACKGROUND_WHITE = "\033[47m"
BACKGROUND_DARK_WHITE = "\033[100m"
BACKGROUND_LIGHT_GREEN = "\033[102m"

RESET_BG = "\033[49m"
RESET = "\033[0m"

# symbols
ERROR_CROSS_SYMBOL = f"{RED}✕✕✕✕✕{RESET}"

SUITS = {
    "hearts": "♥",
    "diamonds": "♦",
    "clubs": "♣",
    "spades": "♠"
}

SUIT_COLORS = {
    "hearts": "\033[31m",    # Red
    "diamonds": "\033[31m",  # Red
    "clubs": "\033[30m",     # Black
    "spades": "\033[30m"     # Black
}

# Mapping for human-friendly rank output
rank_symbols = {
    "0": " ",  # Empty card
    "1": "A",
    "11": "J",
    "12": "Q",
    "13": "K",
}

CELL_WIDTH = 5  # Width of each cell in the board display (must be odd and greater or equal to 3)
CELL_HEIGHT = 3  # Height of each cell in the board display (must be odd)

class Card:
    row: int =0
    column: int =0
    is_completed: bool = False # is in the correct position in the board
    suit: str
    rank: str

    def __init__(self, suit: str, rank: str):
        """
        suit: string, one of suits keys
        rank: string, must be between 0 and 14 inclusive, where:
            - "0" represents an empty card
            - "2" to "10" represent cards 2 to 10
            - "1" represents an Ace
            - "11" represents a Jack
            - "12" represents a Queen
            - "13" represents a King
        """
        if suit not in SUITS and suit != "empty":
            raise ValueError(f"Invalid suit: {suit}. Valid suits are: {', '.join(SUITS.keys())} or 'empty'.")
        self.suit = suit

        if not int(rank) in range(14):
            raise ValueError("Rank must be between 0 and 14, inclusive.")
        if (suit == "empty") != (rank == "0"):
            raise ValueError("An empty card must have a rank of '0', and a non-empty card cannot have a rank of '0'.")
        self.rank: str = rank

        self.is_empty = (rank == "0")

    def __str__(self):
        # return f"Card('{self.suit}','{self.rank}')"
        if self.is_empty:
            if SHOW_POS_IN_EMPTY_CARDS:
                white_space = " " * ((CELL_WIDTH - 3) // 2)
                if self.column and len(str(self.column)) == 2:
                    # If rank is two characters (e.g., "10"), ignore white space at end
                    return f"{white_space}{BACKGROUND_WHITE}{BLACK}{self.row},{self.column}{RESET}"
                return f"{white_space}{BACKGROUND_WHITE}{BLACK}{self.row},{self.column}{RESET}{white_space}"
            else:
                return " " * CELL_WIDTH
            
        bg_color = BACKGROUND_LIGHT_GREEN if self.is_completed else RESET_BG

        display_rank = rank_symbols.get(str(self.rank), str(self.rank))
        white_space = " " * ((CELL_WIDTH - 3) // 2)
        if len(str(display_rank)) > 1:
            card_str = white_space + f"{bg_color}{SUITS[self.suit]}{display_rank}{RESET}" + white_space
        else:
            card_str = white_space + f"{bg_color}{SUITS[self.suit]} {display_rank}{RESET}" + white_space

        return f"{SUIT_COLORS[self.suit]}{card_str}{RESET}"

    def __repr__(self):
        return self.__str__()

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Card):
            return NotImplemented
        return self.suit == other.suit and self.rank == other.rank
    
    def __hash__(self):
        return hash((self.suit, self.rank))

    # def __lt__(self, other: object) -> bool:
    #     if not isinstance(other, Card):
    #         return NotImplemented
    #     return (self.rank, self.suit) < (other.rank, other.suit)

    # def __gt__(self, other: object) -> bool:
    #     if not isinstance(other, Card):
    #         return NotImplemented
    #     return (self.rank, self.suit) > (other.rank, other.suit)

    def set_position(self, row: int, column: int):
        self.row = row
        self.column = column

    def set_completed(self):
        self.is_completed = True

    def get_position(self) -> tuple[int, int]:
        return self.row, self.column

    def is_empty_card(self) -> bool:
        return self.is_empty

class Board:
    cards_completed: int = 0 

    def __init__(self):
        self.board = self.generate_board()

    def __str__(self):
        try:
            def top_border():
                return "┌" + "┬".join("─" * CELL_WIDTH for _ in self.board[0]) + "┐\n"

            def mid_border():
                return "├" + "┼".join("─" * CELL_WIDTH for _ in self.board[0]) + "┤\n"

            def bottom_border():
                return "└" + "┴".join("─" * CELL_WIDTH for _ in self.board[0]) + "┘\n"

            board_str = top_border()
            for r, row in enumerate(self.board):
                for line_num in range(CELL_HEIGHT):
                    if line_num == CELL_HEIGHT // 2:
                        line_content = "│" + "│".join(f"{str(card):<{CELL_WIDTH}}" for card in row) + "│\n"
                    else:
                        line_content = "│" + "│".join(" " * CELL_WIDTH for _ in row) + "│\n"
                    board_str += line_content
                if r < len(self.board) - 1:
                    board_str += mid_border()
            board_str += bottom_border()
            return board_str
        except:
            return str(self.board)

    def calculate_points(self) -> float:
        # find out the number of completed columns
        completed_columns = 0
        for i in range(13):
            col = [self.board[row][i] for row in range(4)]
            ranks = [card.rank for card in col]
            if len(set(ranks)) == 1 and not col[0].is_empty_card():
                completed_columns += 1

        # find number of rows that are completed 
        completed_rows = 0
        for row in self.board:
            if row[12].is_completed:
                completed_rows += 1

        # this is where point tuning can happen
        return self.cards_completed * 2 + completed_columns * 5 + completed_rows * 25

    def _set_card_positions(self, board: list[list[Card]]):
        for row_index, row in enumerate(board):
            for col_index, card in enumerate(row):
                card.set_position(row_index, col_index)

    def custom_board(self, board: list[list[Card]]) -> list[list[Card]]:
        if len(board) != 4 or any(len(row) != 14 for row in board):
            raise ValueError("Custom board must be 4 rows of 14 cards each.")

        for row_idx, row in enumerate(board):
            # Check ace in first column
            first_card = row[0]
            if first_card.rank != "1":
                raise ValueError(f"Row {row_idx}: First card must be an Ace, got {first_card.rank} of {first_card.suit}")
            first_card.set_completed()

            # Check empty card in second column
            second_card = row[1]
            if not second_card.is_empty_card():
                raise ValueError(f"Row {row_idx}: Second card must be empty, got {second_card.rank} of {second_card.suit}")

        self._set_card_positions(board)
        self.board = board
        return board

    def generate_board(self) -> list[list[Card]]:
        aces = [Card(suit, "1") for suit in SUITS.keys()]
        for ace in aces:
            ace.set_completed()
        random.shuffle(aces)

        cards_without_aces: list[Card] = []
        for suit in SUITS.keys():
            for rank in range(2, 14):
                cards_without_aces.append(Card(suit, str(rank)))
        random.shuffle(cards_without_aces)

        board: list[list[Card]] = []
        for i in range(4):
            row = [aces[i], Card("empty", "0")] + cards_without_aces[i*12:(i+1)*12]
            board.append(row)

        self._set_card_positions(board)

        # print(board)
        return board
    
    def get_next_card(self, card: Card) -> Card | None:
        if card.rank == "13" or card.is_empty_card():  # king or empty card
            return None
        
        next_rank = str(int(card.rank) + 1)
        return Card(card.suit, next_rank)
    
    def get_prev_card(self, card: Card) -> Card | None:
        if card.rank == "1" or card.is_empty_card():  # king or empty card
            return None
        
        prev_rank = str(int(card.rank) - 1)
        return Card(card.suit, prev_rank)

    def find_card_pos(self, card: Card) -> tuple[int, int] | None:
        for r in self.board:
            for c in r:
                if c == card:
                    return c.get_position()
        return None
    
    def get_card(self, row: int, column: int) -> Card:
        if not (0 <= row < 4 and 0 <= column < 14):
            raise IndexError("Row must be between 0 and 3, and column must be between 0 and 13.")
        return self.board[row][column]
    
    def get_possible_moves(self) -> list[tuple[tuple[int, int], tuple[int, int]]]:
        possible_moves: list[tuple[tuple[int, int], tuple[int, int]]] = []

        for row in self.board:
            for i, empty_card in enumerate(row):
                # ignore non-empty cards
                if not empty_card.is_empty_card():
                    continue

                previous_card = row[i - 1] if i > 0 else None
                # if there is no previous card, skip this empty card (shouldnt happen, but just in case)
                if not previous_card:
                    continue

                should_be_next_card = self.get_next_card(previous_card)
                if not should_be_next_card:
                    continue
                from_position = self.find_card_pos(should_be_next_card)
                target_position = empty_card.get_position()
                if not from_position:
                    continue

                if should_be_next_card:
                    possible_moves.append((from_position, target_position))

        return possible_moves
    
    def move_card(self, from_pos: tuple[int, int], target_pos: tuple[int, int]) -> float:
        points_before_move = self.calculate_points()
        from_row, from_column = from_pos
        target_row, target_column = target_pos
        if not (0 <= target_row < 4 and 0 <= target_column < 14) or not (0 <= from_row < 4 and 0 <= from_column < 14):
            # print("Invalid from or target position. Must be within the board dimensions (4 rows, 13 columns).")
            return -1
        
        target_card = self.board[target_row][target_column]
        if not target_card.is_empty_card():
            # print(f"Target position ({target_row}, {target_column}) is not empty. Cannot move {card} there.")
            return -1
        

        card = self.board[from_row][from_column]
        if card.is_empty_card():
            # print(f"Card at position ({from_row}, {from_column}) is empty. Cannot move an empty card.")
            return -1        
        
        # move can be done ->

        # set the card to the new/target position
        card.set_position(target_row, target_column)
        self.board[target_row][target_column] = card

        # remove the card from its old position (set it to an empty card)
        new_empty_card = Card("empty", "0")
        new_empty_card.set_position(from_row, from_column)
        self.board[from_row][from_column] = new_empty_card

        # mark the card as completed if it is in the correct position (ie. is in sequence with the previous card) and the previous card is completed
        # e.g., if the card is 2 of hearts, the previous card should be  of hearts, and it should be completed
        should_be_prev_card = self.get_prev_card(card)
        is_prev_card = self.board[target_row][target_column - 1] if target_column > 0 else None
        if should_be_prev_card and should_be_prev_card == is_prev_card:
            if is_prev_card and is_prev_card.is_completed:
                card.set_completed()
                self.cards_completed += 1

                # edge case where the card after this card is in sequence with this card, and therefore should be set as completed as well
                while True:
                    should_be_next_card = self.get_next_card(card)
                    if not should_be_next_card:
                        break
                    
                    is_next_card = self.board[target_row][target_column + 1] if target_column < 13 else None
                    if is_next_card and is_next_card == should_be_next_card:
                        is_next_card.set_completed()
                        self.cards_completed += 1
                        target_column += 1
                        card = is_next_card
                    else:
                        break
        return self.calculate_points() - points_before_move
    
    def is_win_condition_met(self) -> bool:
        # checks if all non-empty cards are completed (i.e., in the correct position)
        # shouldnt need both here, but alas
        return self.count_completed_rows() == 4 and self.count_completed_columns() == 13
    
    def count_completed_columns(self) -> int:
        completed_columns = 0
        for i in range(13):
            col = [self.board[row][i] for row in range(4)]
            ranks = [card.rank for card in col]
            if len(set(ranks)) == 1 and not col[0].is_empty_card():
                completed_columns += 1
        return completed_columns
    
    def count_completed_rows(self) -> int:
        completed_rows = 0
        for row in self.board:
            if row[12].is_completed:
                completed_rows += 1
        return completed_rows

    def shuffle_board(self):
        deck: list[Card] = []
        new_rows: list[list[Card]] = []
        row_length = len(self.board[0])

        for i in range(4):
            row = self.board[i]
            new_row: list[Card] = []
            j = 0

            while j < row_length:
                first_card = row[j]
                new_row.append(first_card)

                # as long as the next card (card after the current one) is the next in sequence (e.g., 2 after 1, 3 after 2, etc.), keep adding to the new row
                while (
                    j < row_length - 1 and
                    self.get_next_card(row[j]) == row[j + 1]
                ):
                    j += 1
                    new_row.append(row[j])

                # Once sequence breaks, collect remaining non-empty cards into deck, which will be used to fill the rest of the rows randomly
                if j < row_length - 1:
                    for card in row[j + 1:]:
                        if not card.is_empty_card():
                            deck.append(card)
                    break

                j += 1

            # Insert empty card after preserved sequence (after the last card of the sequence)
            new_row.append(Card("empty", "0"))

            new_rows.append(new_row)

        # Fill the remaining rows with random cards from the deck created above
        new_board: list[list[Card]] = []
        for new_row in new_rows:
            missing_card_count = row_length - len(new_row)
            if missing_card_count > 0 and deck:
                remaining_cards = random.sample(deck, missing_card_count)
                # remove the selected cards from the deck to avoid duplicates
                for card in remaining_cards:
                    deck.remove(card)
                new_row.extend(remaining_cards)
            new_board.append(new_row)

        # Update positions and save board
        self._set_card_positions(new_board)
        self.board = new_board

    def numeric_board(self) -> list[list[int]]:
        """
        Returns a numeric representation of the board for AI representation.
        Empty cards are -1, and other cards are represented by a unique number across suits.
        """
        suit_order = list(SUITS.keys())
        numeric_board: list[list[int]] = []

        for row in self.board:
            numeric_row: list[int] = []
            for card in row:
                if card.is_empty_card():
                    numeric_row.append(-1)
                else:
                    # Get numeric rank with suit offset
                    suit_index = suit_order.index(card.suit)
                    rank = int(card.rank) + 13 * suit_index
                    numeric_row.append(rank)
            numeric_board.append(numeric_row)

        return numeric_board

class Agent(Protocol):
    def choose_move(self, board: Board, possible_moves: list[tuple[tuple[int, int], Card]]) -> tuple[tuple[int, int], Card]:
        ...

class RandomAgent(Agent):
    def choose_move(self, board: Board, possible_moves: list[tuple[tuple[int, int], Card]]) -> tuple[tuple[int, int], Card]:
        return random.choice(possible_moves)
    
    def __str__(self):
        return "Random Agent"
    
class HumanAgent(Agent):
    def choose_move(self, board: Board, possible_moves: list[tuple[tuple[int, int], Card]]) -> tuple[tuple[int, int], Card]:
        if not possible_moves:
            raise ValueError("No possible moves available.")

        print("Possible moves:")
        for i, move in enumerate(possible_moves):
            pos = move[0]
            card = move[1]
            print(f"[{i}] Move {card} to ({pos[0]},{pos[1]})")

        while True:
            try:
                choice = int(input("Choose a move option: "))
                if choice == -1: 
                    return random.choice(possible_moves)

                if choice < 0 or choice >= len(possible_moves):
                    print(f"Invalid choice. Please choose a number between 0 and {len(possible_moves) - 1} or -1 (random choice).")
                    continue
                
                move = possible_moves[choice]
                print(f"You chose to move {move[1]} to {move[0]}.")

                return move
            except ValueError:
                print("Invalid input. Please enter a number.")
            except IndexError:
                print("Invalid choice. Please choose a valid option from the list.")
            except Exception as e:
                print(f"An unexpected error occurred: {e}")

    def __str__(self):
        return "Human Agent"

# class PlayGame:
#     def __init__(self, agent: Agent, custom_board: Optional[list[list[Card]]] = None) -> None:
#         self.game_over: bool = False
#         self.result: tuple[int, bool] = (0, False)
#         self.board = Board()
#         self.agent = agent

#         if custom_board:
#             try:
#                 self.board.custom_board(custom_board)
#             except ValueError as e:
#                 print(f"Error when setting custom board: {e}")
#                 return
            
#         for _ in range(NUMBER_OF_SHUFFLES_ALLOWD):
#             result = self.run_round()
#             if result == "no_moves":
#                 # this check is only to avoid extra loop(s) when the game is won before last turn 
#                 if self.board.is_win_condition_met():
#                     break
#                 if isinstance(self.agent, HumanAgent):
#                     print("No moves left, shuffling...")
#                 self.board.shuffle_board()

#         if self.board.is_win_condition_met():
#             self.result = self.board.cards_completed, True
#             game_over = True # type: ignore
#         else:
#             self.result = self.board.cards_completed, False
#             game_over = False # type: ignore

#     def run_round(self) -> str:
#         while True:
#             if isinstance(self.agent, HumanAgent):
#                 print("Current board:")
#                 print(self.board)
#                 self.print_score()

#             possible_moves = self.board.get_possible_moves()
#             if not possible_moves:
#                 return "no_moves"

#             # get agent to choose a move
#             target_pos, card_to_move = self.agent.choose_move(self.board, possible_moves)

#             # do the move
#             move_result = self.board.move_card(card_to_move, target_pos)
            
#             if not move_result: # impossible to happen?
#                 print(f"Invalid move: {card_to_move} to {target_pos}. Try again.")
#                 continue

#     def reset_game(self) -> None:
#         self.game_over = False
#         self.result = (0, False)
#         self.board = Board()

#     def print_score(self, string: str = "You Have") -> None:
#         POINT_MULTIPLIER = 1
#         POINTS_FOR_FILLED_COLUMN = 0

#         score_message = f"{string}: {(self.board.cards_completed + (self.board.number_of_filled_columns() - 1) * POINTS_FOR_FILLED_COLUMN) * POINT_MULTIPLIER} Points"
#         print("\n")
#         print("┌" + "─" * (len(score_message) + 6) + "┐")
#         print("│   " + score_message + "   │")
#         print("└" + "─" * (len(score_message) + 6) + "┘")
#         print("\n")


# scores: list[tuple[int, bool]] = []
# n = 500_000
# games_won: int = 0

# for i in tqdm(range(n), desc="Simulating games"):
#     # agent = HumanAgent()
    
#     agent = RandomAgent()
#     game = PlayGame(agent)
#     score, did_win = game.result
#     scores.append((score, did_win))


# with open("scores.csv", "w", newline="") as f:
#     writer = csv.writer(f)
#     writer.writerow(["Score", "Won"])
#     for score in scores:
#         writer.writerow(score)