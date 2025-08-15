# src/utils.py
def flatten(lst):
    """Flatten nested lists."""
    return [item for sublist in lst for item in sublist]

def pad_cards(cards, total=5):
    """Pad community cards to fixed length."""
    while len(cards) < total:
        cards.append("0♠")  # placeholder
    return cards
