from deck import Deck

class Engine:
    class Player:
        def __init__(self, name: str):
            self.name = name
            self.hand = []

        def __repr__(self):
            return f"Player({self.name}, hand={self.hand})"

    def __init__(self, player_names):
        self.deck = Deck()
        self.players = [Engine.Player(name) for name in player_names]
        self.community_cards = []
        self.pot = 0

    def deal_hole_cards(self):
        for player in self.players:
            # Always store **list of strings**
            cards = self.deck.draw(2)
            player.hand = cards if isinstance(cards, list) else [cards]

    def deal_flop(self):
        cards = self.deck.draw(3)
        self.community_cards += cards if isinstance(cards, list) else [cards]

    def deal_turn(self):
        card = self.deck.draw(1)
        self.community_cards.append(card if isinstance(card, str) else card[0])

    def deal_river(self):
        card = self.deck.draw(1)
        self.community_cards.append(card if isinstance(card, str) else card[0])

    def show_table(self):
        print("=== Table State ===")
        for player in self.players:
            print(f"{player.name} hand: {player.hand}")
        print(f"Community cards: {self.community_cards}")
        print(f"Deck remaining: {len(self.deck)}")
        print(f"Pot: {self.pot}")
