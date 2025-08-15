# src/encode.py
from typing import List

class Encoder:
    """
    Encode poker hand + community cards + num_opponents into numeric feature vector.
    """
    RANK_MAP = {'2':2,'3':3,'4':4,'5':5,'6':6,'7':7,'8':8,'9':9,'10':10,'J':11,'Q':12,'K':13,'A':14}
    SUIT_MAP = {'♠':0,'♥':1,'♦':2,'♣':3}

    @classmethod
    def encode_card(cls, card: str):
        rank, suit = card[:-1], card[-1]
        return [cls.RANK_MAP.get(rank, 0), cls.SUIT_MAP.get(suit, 0)]

    @classmethod
    def encode_hand(cls, hand: List[str], community: List[str], num_opponents: int):
        features = []
        for c in hand + community:
            features.extend(cls.encode_card(c))
        # Pad to fixed length (2 hole + 5 community cards * 2 features = 14)
        while len(features) < 14:
            features.extend([0, 0])
        features.append(num_opponents)
        return features
