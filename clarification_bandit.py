#G:\brainbot\core\cognition\clarification_bandit.py   -- Created by: David Kistner(aka: Nightmare, Obscurous, StarCry, Unconditional Love, Master3, Lonut)




import random




class ClarifyBandit:

    def __init__(self, eps=0.1):

        self.eps = eps
        self.values = {"clarify": 0.0, "answer": 0.0}
        self.counts = {"clarify": 1, "answer": 1}

    def choose(self):

        if random.random() < self.eps:
            return random.choice(["clarify", "answer"])
        return max(self.values, key=self.values.get)

    def update(self, action, reward):

        self.counts[action] += 1
        n = self.counts[action]
        self.values[action] += (reward - self.values[action]) / n
