#G:\brainbot\perception\intent_classifier.py   -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




from sklearn.linear_model import LogisticRegression




class IntentClassifier:

    def __init__(self):

        self.model = LogisticRegression(max_iter=500)

    def train(self, X, y):

        self.model.fit(X, y)

    def predict(self, features):

        return self.model.predict([features])[0]
