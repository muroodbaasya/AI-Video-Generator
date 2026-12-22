import argparse
import sys

from .omniroute import OmniRoute
from .superpowers import SuperPowers
from .caveman import Caveman
from .claude_code_setup import ClaudeCodeSetup
from .claude_security import ClaudeSecurity


def _show_omniroute(args):
    print("--- OmniRoute! ---")
    router = OmniRoute()
    router.add_route("home", lambda: "Welcome to OmniRoute Home!")
    router.add_route("status", lambda: "OmniRoute is fully operational.")
    router.add_web_route("GET", "/api/v1/users", lambda: {"status": "success", "data": ["Alice", "Bob"]})
    router.add_web_route("POST", "/api/v1/submit", lambda: "Data received successfully")
    print("CLI:", router.dispatch("home"))
    print("CLI:", router.dispatch("status"))
    print("Web:", router.dispatch_web("GET", "/api/v1/users"))
    print("Web:", router.dispatch_web("POST", "/api/v1/submit"))
    print("Web:", router.dispatch_web("GET", "/api/v1/unknown"))
    print("Type:", router.type_something("Hello"))


def _show_superpowers(args):
    print("--- SuperPowers! ---")
    hero = SuperPowers("SuperClaude")
    print("Powers:", hero.list_powers())
    print(hero.activate("speed", 200))
    print(hero.activate("strength", 150))
    print(hero.activate("wisdom", 90))
    for result in hero.activate_all(100):
        print(result)


def _show_caveman(args):
    print("--- Caveman! ---")
    guy = Caveman("Ug")
    print("Tools:", guy.list_tools())
    print(guy.hunt())
    print(guy.cook())
    print("15+7 =", guy.simple_calculate(15, 7, "add"))
    print("15-7 =", guy.simple_calculate(15, 7, "sub"))
    print("15*7 =", guy.simple_calculate(15, 7, "mul"))


def _show_setup(args):
    print("--- Claude Code Setup! ---")
    setup = ClaudeCodeSetup()
    if args.model:
        print(setup.set_config("model", args.model))
    print(setup.show_setup())


def _show_security(args):
    print("--- Claude Security! ---")
    sec = ClaudeSecurity(strict_mode=args.strict)
    print("Mode:", "strict" if args.strict else "normal")
    print("Sanitized:", sec.sanitize_input("<script>alert('xss')</script>"))
    print("Valid path:", sec.validate_path("/home/user/data/file.txt"))
    print("Invalid path:", sec.validate_path("../etc/passwd"))
    print("Secret detected:", sec.scan_for_issues("api_key=sk_live_123456"))
    print("Report:", sec.get_security_report())


MODULES = {
    "omniroute": _show_omniroute,
    "superpowers": _show_superpowers,
    "caveman": _show_caveman,
    "setup": _show_setup,
    "security": _show_security,
}

ALIASES = {
    "route": "omniroute",
    "super": "superpowers",
    "powers": "superpowers",
    "cave": "caveman",
    "setup": "setup",
    "claude-setup": "setup",
    "security": "security",
    "sec": "security",
}


def build_parser():
    parser = argparse.ArgumentParser(
        prog="python -m claude_toolkit",
        description="Jalankan demo modul Claude Code Toolkit.",
    )
    parser.add_argument(
        "module",
        nargs="?",
        default="all",
        help="Modul yang dijalankan (default: all). "
        "Nama valid: omniroute, superpowers, caveman, setup, security. "
        "Alias: route, super, powers, cave, sec, claude-setup.",
    )
    parser.add_argument("--model", help="Untuk setup: ubah model di config sebelum menampilkan.")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Untuk security: aktifkan mode sanitasi ketat.",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("-h", "--help"):
        parser.print_help()
        return 0
    if argv and argv[0] in ALIASES:
        argv[0] = ALIASES[argv[0]]
    target = argv[0] if argv and not argv[0].startswith("-") else "all"
    if target not in MODULES and target != "all":
        parser.error(
            f"modul tidak dikenal: {target}. Pilih: {', '.join(MODULES)} (atau 'all')"
        )
    if target == "all":
        argv = [mod for mod in argv if mod != "all"]
    args = parser.parse_args(argv)
    print("Halo dari Claude Code Toolkit!\n")
    if target == "all":
        for name, fn in MODULES.items():
            fn(args)
            print()
    else:
        MODULES[target](args)
    return 0


if __name__ == "__main__":
    sys.exit(main())