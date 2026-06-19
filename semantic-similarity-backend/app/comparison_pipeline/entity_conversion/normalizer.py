import spacy


class Normalizer:
    def __init__(self, model_name="en_core_web_sm"):
        # load once
        self.nlp = spacy.load(model_name)

    def lemma(self, word: str) -> str:
        doc = self.nlp(word)
        return doc[0].lemma_
