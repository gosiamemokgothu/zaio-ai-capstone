import faiss
import numpy as np
from fastembed import TextEmbedding


class Encoder:
    def __init__(self):
        self.model = TextEmbedding('sentence-transformers/all-MiniLM-L6-v2', threads=3)

    def encode(self, texts):
        matrix = np.array(list(self.model.embed(texts, batch_size=16)), dtype='float32')
        faiss.normalize_L2(matrix)
        return matrix
