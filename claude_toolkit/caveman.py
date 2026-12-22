class Caveman:
    def __init__(self, name="Caveman"):
        self.name = name
        self.tools = ["stone_axe", "fire_stick", "digging_club"]

    def make_tool(self, material="stone"):
        self.tools.append(f"{material}_tool")
        return f"{self.name} made a {material} tool!"

    def hunt(self, game="mammoth"):
        return f"{self.name} hunts {game} with stone axe!"

    def cook(self, food="root"):
        return f"{self.name} cooks {food} over fire!"

    def list_tools(self):
        return self.tools.copy()

    def simple_calculate(self, a, b, op="add"):
        if op == "add":
            return a + b
        elif op == "sub":
            return a - b
        elif op == "mul":
            return a * b
        elif op == "div":
            return a // b if b != 0 else "Whaa? Divide by zero?!"
        return "Unknown operation, Caveman no know!"