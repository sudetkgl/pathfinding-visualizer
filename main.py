import sys
import heapq
from collections import deque

import pygame

pygame.init()

# =========================
# WINDOW SETTINGS
# =========================
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 1100

TOP_BAR_HEIGHT = 100
SIDE_PANEL_WIDTH = 340
PADDING = 24
CARD_GAP = 18

ROWS = 20
GRID_SIZE = 760
CELL_SIZE = GRID_SIZE // ROWS

GRID_X = PADDING
GRID_Y = TOP_BAR_HEIGHT + PADDING

WIN = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Pathfinding Visualizer")

# =========================
# COLORS
# =========================
BG = (15, 23, 35)
TOP_BAR = (22, 32, 48)
CARD = (27, 39, 58)
CARD_BORDER = (42, 58, 82)

GRID_BG = (245, 247, 250)
GRID_LINE = (205, 212, 220)
GRID_BORDER = (225, 230, 236)

TEXT_PRIMARY = (245, 247, 250)
TEXT_SECONDARY = (185, 195, 210)
ACCENT = (90, 150, 255)

START_COLOR = (46, 204, 113)
END_COLOR = (231, 76, 60)
VISITED_COLOR = (52, 152, 219)
PATH_COLOR = (241, 196, 15)
BARRIER_COLOR = (52, 73, 94)
WEIGHTED_COLOR = (142, 68, 173)

WEIGHT_COST = 100

# =========================
# FONTS
# =========================
TITLE_FONT = pygame.font.SysFont("arial", 34, bold=True)
SUBTITLE_FONT = pygame.font.SysFont("arial", 18)
SECTION_FONT = pygame.font.SysFont("arial", 22, bold=True)
TEXT_FONT = pygame.font.SysFont("arial", 18)
SMALL_FONT = pygame.font.SysFont("arial", 16)
STAT_FONT = pygame.font.SysFont("arial", 17, bold=True)

# =========================
# GLOBAL STATS
# =========================
current_algorithm = "None"
visited_nodes_count = 0
path_length = 0
total_cost = 0

# =========================
# CARD HEIGHTS
# =========================
CONTROLS_CARD_H = 280
LEGEND_CARD_H = 250
STATUS_CARD_H = (
    WINDOW_HEIGHT
    - TOP_BAR_HEIGHT
    - (PADDING * 2)
    - CONTROLS_CARD_H
    - LEGEND_CARD_H
    - (CARD_GAP * 2)
)

# =========================
# CARD LAYOUT
# =========================
CARD_TITLE_TOP = 16
CARD_TITLE_LEFT = 18
CARD_CONTENT_TOP = 74
CARD_CONTENT_LEFT = 18


class Spot:
    def __init__(self, row, col):
        self.row = row
        self.col = col
        self.x = GRID_X + col * CELL_SIZE
        self.y = GRID_Y + row * CELL_SIZE
        self.color = GRID_BG
        self.neighbors = []
        self.previous = None
        self.weight = 1

    def __hash__(self):
        return hash((self.row, self.col))

    def is_barrier(self):
        return self.color == BARRIER_COLOR

    def is_start(self):
        return self.color == START_COLOR

    def is_end(self):
        return self.color == END_COLOR

    def is_weighted(self):
        return self.color == WEIGHTED_COLOR

    def reset(self):
        self.color = GRID_BG
        self.previous = None
        self.weight = 1

    def clear_search(self):
        if not self.is_start() and not self.is_end() and not self.is_barrier():
            if self.is_weighted():
                self.color = WEIGHTED_COLOR
                self.weight = WEIGHT_COST
            else:
                self.color = GRID_BG
                self.weight = 1
        self.previous = None

    def make_start(self):
        self.color = START_COLOR
        self.weight = 1

    def make_end(self):
        self.color = END_COLOR
        self.weight = 1

    def make_barrier(self):
        self.color = BARRIER_COLOR

    def make_weighted(self):
        self.color = WEIGHTED_COLOR
        self.weight = WEIGHT_COST

    def make_visited(self):
        if not self.is_start() and not self.is_end() and not self.is_weighted():
            self.color = VISITED_COLOR

    def make_path(self):
        if not self.is_start() and not self.is_end():
            self.color = PATH_COLOR

    def draw(self, win):
        pygame.draw.rect(win, self.color, (self.x, self.y, CELL_SIZE, CELL_SIZE))

    def update_neighbors(self, grid):
        self.neighbors = []

        if self.col < ROWS - 1 and not grid[self.row][self.col + 1].is_barrier():
            self.neighbors.append(grid[self.row][self.col + 1])

        if self.row > 0 and not grid[self.row - 1][self.col].is_barrier():
            self.neighbors.append(grid[self.row - 1][self.col])

        if self.col > 0 and not grid[self.row][self.col - 1].is_barrier():
            self.neighbors.append(grid[self.row][self.col - 1])

        if self.row < ROWS - 1 and not grid[self.row + 1][self.col].is_barrier():
            self.neighbors.append(grid[self.row + 1][self.col])


def reset_stats():
    global visited_nodes_count, path_length, total_cost
    visited_nodes_count = 0
    path_length = 0
    total_cost = 0


def make_grid():
    return [[Spot(i, j) for j in range(ROWS)] for i in range(ROWS)]


def draw_grid_background(win):
    outer_rect = pygame.Rect(GRID_X - 3, GRID_Y - 3, GRID_SIZE + 6, GRID_SIZE + 6)
    pygame.draw.rect(win, GRID_BORDER, outer_rect)

    inner_rect = pygame.Rect(GRID_X, GRID_Y, GRID_SIZE, GRID_SIZE)
    pygame.draw.rect(win, GRID_BG, inner_rect)


def draw_grid_lines(win):
    for i in range(ROWS + 1):
        pygame.draw.line(
            win,
            GRID_LINE,
            (GRID_X, GRID_Y + i * CELL_SIZE),
            (GRID_X + GRID_SIZE, GRID_Y + i * CELL_SIZE),
            1,
        )
        pygame.draw.line(
            win,
            GRID_LINE,
            (GRID_X + i * CELL_SIZE, GRID_Y),
            (GRID_X + i * CELL_SIZE, GRID_Y + GRID_SIZE),
            1,
        )


def draw_top_bar(win):
    pygame.draw.rect(win, TOP_BAR, (0, 0, WINDOW_WIDTH, TOP_BAR_HEIGHT))

    title = TITLE_FONT.render("Pathfinding Visualizer", True, TEXT_PRIMARY)
    subtitle = SUBTITLE_FONT.render(
        "Compare BFS, DFS, and Dijkstra on an interactive weighted grid",
        True,
        TEXT_SECONDARY,
    )

    win.blit(title, (PADDING, 18))
    win.blit(subtitle, (PADDING, 62))


def draw_color_item(win, x, y, color, label):
    pygame.draw.rect(win, color, (x, y, 18, 18))
    text = TEXT_FONT.render(label, True, TEXT_PRIMARY)
    win.blit(text, (x + 30, y - 2))


def draw_card(win, x, y, w, h, title):
    pygame.draw.rect(win, CARD, (x, y, w, h), border_radius=12)
    pygame.draw.rect(win, CARD_BORDER, (x, y, w, h), 1, border_radius=12)
    title_surface = SECTION_FONT.render(title, True, TEXT_PRIMARY)
    win.blit(title_surface, (x + CARD_TITLE_LEFT, y + CARD_TITLE_TOP))


def draw_side_panel(win):
    panel_x = GRID_X + GRID_SIZE + 28
    panel_y = GRID_Y
    panel_w = SIDE_PANEL_WIDTH

    gap = 18
    padding_top = 70
    line_gap = 30

    controls = [
        "SPACE  -> Run BFS",
        "D      -> Run DFS",
        "J      -> Run Dijkstra",
        "W + Click -> Add weighted cell",
        "Left Click -> Place nodes/barriers",
        "Right Click -> Erase",
        "T      -> Load demo map",
        "C      -> Clear board",
    ]

    legend_items = [
        (START_COLOR, "Start"),
        (END_COLOR, "End"),
        (WEIGHTED_COLOR, "Weighted Cost"),
        (BARRIER_COLOR, "Barrier"),
        (VISITED_COLOR, "Visited"),
        (PATH_COLOR, "Final Path"),
    ]

    stats = [
        f"Visited Nodes: {visited_nodes_count}",
        f"Path Length: {path_length}",
        f"Total Cost: {total_cost}",
        f"Grid Size: {ROWS} x {ROWS}",
        f"Weighted Cost: {WEIGHT_COST}",
    ]

    # =========================
    # CONTROLS CARD (AUTO HEIGHT)
    # =========================
    controls_h = padding_top + len(controls) * line_gap + 20
    controls_y = panel_y

    draw_card(win, panel_x, controls_y, panel_w, controls_h, "Controls")

    y = controls_y + padding_top
    for item in controls:
        text = SMALL_FONT.render(item, True, TEXT_SECONDARY)
        win.blit(text, (panel_x + 18, y))
        y += line_gap

    # =========================
    # LEGEND CARD (AUTO HEIGHT)
    # =========================
    legend_h = padding_top + len(legend_items) * line_gap + 20
    legend_y = controls_y + controls_h + gap

    draw_card(win, panel_x, legend_y, panel_w, legend_h, "Legend")

    y = legend_y + padding_top
    for color, label in legend_items:
        draw_color_item(win, panel_x + 18, y, color, label)
        y += line_gap

    # =========================
    # STATUS CARD (AUTO HEIGHT)
    # =========================
    status_h = padding_top + (len(stats) + 1) * line_gap + 20
    status_y = legend_y + legend_h + gap

    draw_card(win, panel_x, status_y, panel_w, status_h, "Status")

    y = status_y + padding_top

    algo_text = STAT_FONT.render(f"Algorithm: {current_algorithm}", True, ACCENT)
    win.blit(algo_text, (panel_x + 18, y))
    y += line_gap

    for line in stats:
        txt = TEXT_FONT.render(line, True, TEXT_SECONDARY)
        win.blit(txt, (panel_x + 18, y))
        y += line_gap


def draw(win, grid):
    win.fill(BG)
    draw_top_bar(win)
    draw_grid_background(win)

    for row in grid:
        for spot in row:
            spot.draw(win)

    draw_grid_lines(win)
    draw_side_panel(win)
    pygame.display.update()


def get_clicked_pos(pos):
    x, y = pos

    if x < GRID_X or x >= GRID_X + GRID_SIZE or y < GRID_Y or y >= GRID_Y + GRID_SIZE:
        return None

    col = (x - GRID_X) // CELL_SIZE
    row = (y - GRID_Y) // CELL_SIZE
    return row, col


def clear_algorithm_marks(grid):
    for row in grid:
        for spot in row:
            spot.clear_search()


def prepare_algorithm(grid):
    reset_stats()
    clear_algorithm_marks(grid)
    for row in grid:
        for spot in row:
            spot.update_neighbors(grid)


def reconstruct_path(end_node, draw_func):
    global path_length, total_cost

    current = end_node
    path_nodes = []

    while current.previous:
        path_nodes.append(current)
        current = current.previous

    path_nodes.reverse()

    if path_nodes:
        total_cost = sum(node.weight for node in path_nodes)
        path_length = len(path_nodes)

    current = end_node.previous
    while current and not current.is_start():
        current.make_path()
        current = current.previous
        draw_func()


def bfs(draw_func, start, end):
    global visited_nodes_count

    queue = deque([start])
    visited = {start}

    while queue:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        current = queue.popleft()

        if current == end:
            reconstruct_path(end, draw_func)
            return True

        for neighbor in current.neighbors:
            if neighbor not in visited:
                visited.add(neighbor)
                neighbor.previous = current
                queue.append(neighbor)
                visited_nodes_count += 1
                neighbor.make_visited()

        draw_func()

    return False


def dfs(draw_func, start, end):
    global visited_nodes_count

    stack = [start]
    visited = {start}

    while stack:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        current = stack.pop()

        if current == end:
            reconstruct_path(end, draw_func)
            return True

        for neighbor in current.neighbors:
            if neighbor not in visited:
                visited.add(neighbor)
                neighbor.previous = current
                stack.append(neighbor)
                visited_nodes_count += 1
                neighbor.make_visited()

        draw_func()

    return False


def dijkstra(draw_func, grid, start, end):
    global visited_nodes_count

    distances = {spot: float("inf") for row in grid for spot in row}
    distances[start] = 0

    counter = 0
    pq = [(0, counter, start)]
    visited = set()

    while pq:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

        current_distance, _, current = heapq.heappop(pq)

        if current in visited:
            continue

        visited.add(current)

        if current == end:
            reconstruct_path(end, draw_func)
            return True

        for neighbor in current.neighbors:
            new_distance = current_distance + neighbor.weight

            if new_distance < distances[neighbor]:
                distances[neighbor] = new_distance
                neighbor.previous = current
                counter += 1
                heapq.heappush(pq, (new_distance, counter, neighbor))
                visited_nodes_count += 1

                if not neighbor.is_weighted():
                    neighbor.make_visited()

        draw_func()

    return False


def build_demo_map(grid):
    start = grid[10][1]
    end = grid[10][18]

    start.make_start()
    end.make_end()

    for col in range(2, 18):
        grid[10][col].make_weighted()

    for col in range(4, 17):
        grid[8][col].make_barrier()

    start.make_start()
    end.make_end()

    return start, end


def main():
    global current_algorithm

    grid = make_grid()
    start = None
    end = None
    running = True

    while running:
        draw(WIN, grid)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            keys = pygame.key.get_pressed()

            if pygame.mouse.get_pressed()[0]:
                clicked = get_clicked_pos(pygame.mouse.get_pos())
                if clicked is not None:
                    row, col = clicked
                    spot = grid[row][col]

                    if not start and spot != end:
                        start = spot
                        start.make_start()

                    elif not end and spot != start:
                        end = spot
                        end.make_end()

                    elif spot != start and spot != end:
                        if keys[pygame.K_w]:
                            spot.make_weighted()
                        else:
                            spot.make_barrier()

            elif pygame.mouse.get_pressed()[2]:
                clicked = get_clicked_pos(pygame.mouse.get_pos())
                if clicked is not None:
                    row, col = clicked
                    spot = grid[row][col]
                    spot.reset()

                    if spot == start:
                        start = None
                    elif spot == end:
                        end = None

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE and start and end:
                    current_algorithm = "BFS"
                    prepare_algorithm(grid)
                    bfs(lambda: draw(WIN, grid), start, end)

                if event.key == pygame.K_d and start and end:
                    current_algorithm = "DFS"
                    prepare_algorithm(grid)
                    dfs(lambda: draw(WIN, grid), start, end)

                if event.key == pygame.K_j and start and end:
                    current_algorithm = "Dijkstra"
                    prepare_algorithm(grid)
                    dijkstra(lambda: draw(WIN, grid), grid, start, end)

                if event.key == pygame.K_c:
                    start = None
                    end = None
                    grid = make_grid()
                    current_algorithm = "None"
                    reset_stats()

                if event.key == pygame.K_t:
                    grid = make_grid()
                    start, end = build_demo_map(grid)
                    current_algorithm = "Demo Map Loaded"
                    reset_stats()

    pygame.quit()


if __name__ == "__main__":
    main()