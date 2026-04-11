def get_seat_layout(total_seats=44):
    """
    Generates a zig-zag seat layout.
    
    Pattern requested:
    Starts at front (bottom), going up to back.
    Row 1 (Bottom): Right Side [2, 1] (1 Window, 2 Aisle) -> Left Side [4, 3] (3 Window, 4 Aisle)
    Row 2: Right Side [6, 5] -> Left Side [8, 7]
    ...
    
    Output: (left_rows, right_rows)
    left_rows: List of lists (e.g., [[4, 3], [8, 7], ...])
    right_rows: List of lists (e.g., [[2, 1], [6, 5], ...])
    
    Note: The UI renders rows top-to-bottom usually. 
    If seat 1 is at the "bottom" (Driver), and the UI lays out rows sequentially,
    we need to be careful.
    
    If the UI logic is:
       Row 0 (Top/Back)
       ...
       Row N (Bottom/Front)
       
    Then we need to generate numbers such that 1,2 are in the last row (Front).
    
    However, standard list iteration renders top-to-bottom.
    Let's assume we want the visual representation:
    
    [Back]
    ...
    [4, 3]   [2, 1]  <-- Row 1 (physically at front)
    [Driver]
    
    Wait, the user said: "o numero 1 ainda começa do lado da janela em baixo".
    "Em baixo" implies the bottom of the screen.
    And "Driver" is at the bottom.
    So Seat 1 is at the bottom right.
    Seat 2 is aisle right.
    Seat 3 is aisle left? No, "3 e 4 é do lado esquerdo... impar na janela".
    So:
    Right Side (Bottom): [2 (Aisle), 1 (Window)]
    Left Side (Bottom):  [4 (Aisle), 3 (Window)] 
    
    Wait, "impar na janela".
    Right: 1 (Window), 2 (Aisle).
    Left: 3 (Window), 4 (Aisle).
    
    Logic:
    Group of 4: [4, 3] [2, 1] (Left - Right)
    Next Row: [8, 7] [6, 5]
    
    We need to generate these rows.
    Since the UI renders top-to-bottom, and 1 is at the bottom, 
    we should generate the rows in reverse order (highest numbers first) 
    so that when appended to the VBoxLayout, the high numbers are at the top and 1 is at the bottom.
    """
    
    left_rows = []
    right_rows = []
    
    # Calculate how many full rows of 4 we have
    full_rows = total_seats // 4
    remainder = total_seats % 4
    
    # We will generate rows starting from seat 1 (Bottom) and then reverse the lists
    # so they render from Top (High) to Bottom (Low/1).
    
    current_seat = 1
    
    # Logic is per row of 4 seats
    # Row 1: Right [2, 1], Left [4, 3]
    
    temp_left = []
    temp_right = []
    
    # Determine the seat numbers for the right and left sides.
    # The original requirement was to have `[23, 24]` as the left bottom, implying
    # odds up to 21/22 for right side, 23..44 for left side?
    # Actually, the user asked for 44 seats, let's look at the original code structure.
    # Right side gets seats 1-22, Left side gets 23-44.

    # Right side: 1 to 22. Pairs: (1,2), (3,4) ... (21,22)
    # Right row order: [Aisle, Window] -> Aisle is even, Window is odd -> [2, 1], [4, 3]...
    right_seat = 1
    while right_seat <= 22:
        if right_seat + 1 <= 22:
            temp_right.append([right_seat + 1, right_seat])
        else:
            temp_right.append([right_seat])
        right_seat += 2
        
    # Left side: 23 to 44. Pairs: (23,24), (25,26) ... (43,44)
    # Left row order: [Window, Aisle] -> Window is odd, Aisle is even -> [23, 24], [25, 26]...
    left_seat = 23
    while left_seat <= total_seats:
        if left_seat + 1 <= total_seats:
            temp_left.append([left_seat, left_seat + 1])
        else:
            temp_left.append([left_seat])
        left_seat += 2

    # Now we have temp_right = [[2,1], [6,5], ...] (from front to back)
    # We want to display back to front.
    
    temp_right.reverse()
    temp_left.reverse()
    
    return temp_left, temp_right
