class OmniRoute:
    def __init__(self):
        self.routes = {}
        self.web_routes = {}

    def add_route(self, path, handler):
        self.routes[path] = handler

    def dispatch(self, path, *args, **kwargs):
        if path in self.routes:
            return self.routes[path](*args, **kwargs)
        return f"Route '{path}' not found!"

    def add_web_route(self, method, path, handler):
        self.web_routes[(method.upper(), path)] = handler

    def dispatch_web(self, method, path, *args, **kwargs):
        key = (method.upper(), path)
        if key in self.web_routes:
            return f"[HTTP {method.upper()} {path}] -> {self.web_routes[key](*args, **kwargs)}"
        return f"[HTTP {method.upper()} {path}] -> 404 Not Found"

    def type_something(self, text):
        return f"Typed: {text} (Processed length: {len(text)})"
