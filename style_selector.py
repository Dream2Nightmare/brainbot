#G:\brainbot\core\cognition\style_selector.py  -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




from sklearn.linear_model import LogisticRegression




class StyleSelector:

    def __init__(self):

        self.model = LogisticRegression()
        self.trained = False

    def features(self, text, persona):

        return [
            len(text), 
            int(text.endswith("?")), 
            persona.get("prefers_step", 0),
            persona.get("poetic_mode", 0),
        ]

    def predict(self, text, persona):

        if not self.trained: return "concise"
        return self.model.predict([self.features(text, persona)])[0]
