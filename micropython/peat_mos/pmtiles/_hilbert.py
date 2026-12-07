def distance_from_point(order: int, x: int, y: int) -> int:
    """Distance of (x, y) along the Hilbert curve covering a 2**order square
    grid, in the orientation the PMTiles spec uses to order tiles."""
    side = 1 << order
    distance = 0
    half = side >> 1
    while half > 0:
        rx = 1 if x & half else 0
        ry = 1 if y & half else 0
        distance += half * half * ((3 * rx) ^ ry)
        if ry == 0:
            if rx == 1:
                x = side - 1 - x
                y = side - 1 - y
            x, y = y, x
        half >>= 1
    return distance
