#G:\brainbot\core\perception\intent_router.py   -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




from sklearn.feature_extraction.text import TfidfVectorizer
from .intent_classifier import IntentClassifier




class IntentRouter:

    def __init__(self):

        self.vec = TfidfVectorizer(max_features=1000, ngram_range=(1,2))
        self.cls = IntentClassifier()
        self._trained = False

    def train(self, texts, labels):

        X = self.vec.fit_transform(texts)
        self.cls.train(X, labels)
        self._trained = True

    def predict(self, text):

        if not self._trained: return "statement"
        X = self.vec.transform([text])
        return self.cls.model.predict(X)[0]
