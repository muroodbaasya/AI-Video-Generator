class SuperPowers:
    def __init__(self, name="Default"):
        self.name = name
        self.powers = {
            "speed": self._boost_speed,
            "strength": self._boost_strength,
            "wisdom": self._boost_wisdom,
        }

    def _boost_speed(self, value):
        return f"[{self.name}] Speed boosted by {value}%!"

    def _boost_strength(self, value):
        return f"[{self.name}] Strength boosted by {value}%!"

    def _boost_wisdom(self, value):
        return f"[{self.name}] Wisdom boosted by {value}%!"

    def activate(self, power, value=100):
        if power in self.powers:
            return self.powers[power](value)
        return f"Unknown power: {power}"

    def activate_all(self, value=100):
        results = []
        for power_name, func in self.powers.items():
            results.append(func(value))
        return results

    def list_powers(self):
        return list(self.powers.keys())