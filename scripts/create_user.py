"""Create or update a user: python -m scripts.create_user EMAIL PASSWORD ROLE[,ROLE...]  (roles may be empty: '')
Demo set: python -m scripts.create_user --demo"""
import sys

from app.auth import save_user

DEMO = [("employee@citadel.dev", ""), ("finance@citadel.dev", "finance"), ("legal@citadel.dev", "legal"),
        ("exec@citadel.dev", "executives"), ("admin@citadel.dev", "admin")]

if __name__ == "__main__":
    if sys.argv[1:] == ["--demo"]:
        for email, roles in DEMO:
            save_user(email, "citadel-demo", [r for r in roles.split(",") if r])
        print("Demo users created (password: citadel-demo):", ", ".join(e for e, _ in DEMO))
    elif len(sys.argv) == 4:
        save_user(sys.argv[1], sys.argv[2], [r for r in sys.argv[3].split(",") if r])
        print("saved", sys.argv[1])
    else:
        sys.exit(__doc__)
